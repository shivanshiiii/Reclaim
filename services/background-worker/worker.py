"""At-least-once consumer. Core owns durable retry state; ACK only after response."""
import os,signal,logging,time
import pika,requests
logging.basicConfig(level=logging.INFO)
stopping=False
def stop(*_):
    global stopping
    stopping=True
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
def consume():
    params=pika.URLParameters(os.getenv('RABBIT_URL','amqp://reclaim:reclaim@rabbitmq:5672'))
    params.heartbeat=600
    with pika.BlockingConnection(params) as connection:
        channel=connection.channel()
        channel.queue_declare(queue='reclaim.dead',durable=True)
        channel.queue_declare(queue='reclaim.jobs',durable=True,arguments={'x-dead-letter-exchange':'','x-dead-letter-routing-key':'reclaim.dead'})
        channel.basic_qos(prefetch_count=1)
        for method,properties,body in channel.consume('reclaim.jobs',inactivity_timeout=2):
            if stopping:break
            if method is None:continue
            try:
                job=body.decode()
                result=requests.post(os.getenv('CORE_URL','http://core-api:8080')+'/internal/jobs/'+job,headers={'X-Service-Token':os.environ['SERVICE_TOKEN']},timeout=400)
                result.raise_for_status()
                if result.json().get('outcome')=='dead':channel.basic_reject(method.delivery_tag,requeue=False)
                else:channel.basic_ack(method.delivery_tag)
            except Exception:
                logging.exception('Job transport failed, scheduling redelivery')
                channel.basic_nack(method.delivery_tag,requeue=True);time.sleep(3)
        channel.cancel()
while not stopping:
    try:consume()
    except Exception:
        logging.exception('Broker unavailable')
        if not stopping:time.sleep(5)

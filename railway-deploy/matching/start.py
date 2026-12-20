"""Run the original FastAPI server and durable RabbitMQ consumer together."""
import os, signal, subprocess, sys, time
processes = [
  subprocess.Popen([sys.executable, "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", os.getenv("PORT","8000")])
]
if os.getenv("RABBIT_WORKER","false")=="true":
    processes.append(subprocess.Popen([sys.executable, "worker.py"]))
def stop(*_):
    for p in processes:
        if p.poll() is None:p.terminate()
    for p in processes:
        try:p.wait(timeout=8)
        except subprocess.TimeoutExpired:p.kill()
    sys.exit(0)
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
while True:
    for p in processes:
        if p.poll() is not None:
            for other in processes:
                if other.poll() is None:other.terminate()
            sys.exit(p.returncode or 1)
    time.sleep(1)

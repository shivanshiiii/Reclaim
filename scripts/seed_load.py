"""Populate disposable DB directly for search and ANN tests; no network load against others."""
import argparse,os,uuid,json,random,time
import psycopg
from evaluate import listing
p=argparse.ArgumentParser();p.add_argument('--size',type=int,choices=[1000,10000,50000],default=1000);p.add_argument('--confirm',required=True);a=p.parse_args()
assert a.confirm=='DISPOSABLE_DB', 'Explicit disposable database confirmation required'
dsn=os.environ['SEED_DATABASE_URL'];uid=str(uuid.uuid4())
with psycopg.connect(dsn) as c:
 with c.cursor() as cur:
  cur.execute("INSERT INTO users(id,email,password,name) VALUES(%s,%s,%s,%s)",(uid,uid+'@example.test','disabled','Synthetic load seed'))
  rng=random.Random(9)
  records=[]
  for i in range(a.size):
   d=listing(i,'FOUND' if i%2 else 'LOST',i%2);data=dict(title='Synthetic '+d['title'],description=d['text'],color=d['color'],brand=d['brand'],area='Benchmark',demo=True)
   records.append((str(uuid.uuid4()),uid,d['type'],d['category'],28.61+rng.uniform(-.1,.1),77.21+rng.uniform(-.1,.1),int(time.time()*1000),json.dumps(data)))
  cur.executemany("INSERT INTO listings(id,owner,kind,category,lat,lon,event_time,data,processing) VALUES(%s,%s,%s,%s,%s,%s,%s,%s::jsonb,'QUEUED')",records)
print('Created synthetic rows:',a.size,'owner:',uid,'(no inferred embeddings; search corpus only)')

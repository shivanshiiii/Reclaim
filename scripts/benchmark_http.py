"""Measured search benchmark against a disposable local environment; no external targets by default."""
import argparse,concurrent.futures,time,platform,json,os
from pathlib import Path
import httpx,numpy as np
p=argparse.ArgumentParser();p.add_argument('--base',default='http://127.0.0.1:8080');p.add_argument('--requests',type=int,default=200);p.add_argument('--workers',type=int,default=8);p.add_argument('--size',type=int,default=1000);p.add_argument('--output',default='benchmarks/results/http-search.json');p.add_argument('--confirm',required=True);a=p.parse_args()
assert a.confirm=='DISPOSABLE_DB'
client=httpx.Client(base_url=a.base,trust_env=False,timeout=10,limits=httpx.Limits(max_connections=a.workers))
def request(i):
 t=time.perf_counter();r=client.get('/api/v1/listings',params={'q':'Synthetic','page':i%5,'size':30});return dict(ms=(time.perf_counter()-t)*1000,status=r.status_code,rows=len(r.json()) if r.status_code==200 else 0)
for i in range(10): request(i)
start=time.perf_counter()
with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as executor: raw=list(executor.map(request,range(a.requests)))
elapsed=time.perf_counter()-start;durations=[r['ms'] for r in raw if r['status']==200]
result=dict(dataset_size=a.size,requests=a.requests,workers=a.workers,warmup=10,elapsed_s=elapsed,rps=len(raw)/elapsed,successes=len(durations),p50_ms=float(np.percentile(durations,50)),p95_ms=float(np.percentile(durations,95)),p99_ms=float(np.percentile(durations,99)),platform=platform.platform(),visible_cpus=os.cpu_count(),database='PostgreSQL 16.8 local direct',configuration='Uncached keyword search; no ANN or AI inference; page size 30; API, client and database same executor',raw=raw)
Path(a.output).write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='raw'},indent=2));assert len(durations)==a.requests

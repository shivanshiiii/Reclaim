import os, secrets
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from engine import embed,rank,MODE,CLIP_REV,MINILM_REV
app=FastAPI(title='Reclaim internal matching service')
TOKEN=os.getenv('SERVICE_TOKEN','dev-internal-change-me')
def verify(x):
    if not secrets.compare_digest(x or '',TOKEN): raise HTTPException(403)
class Embed(BaseModel):
    text:str=Field(max_length=6000)
    images:list[str]=Field(default=[],max_length=5)
class Rank(BaseModel):
    source:dict
    candidates:list[dict]=Field(max_length=300)
@app.get('/health')
def health(): return {'status':'up','encoder':MODE,'model':('clip-vit-b32@'+CLIP_REV+'+minilm-l6-v2@'+MINILM_REV) if MODE=='neural' else 'lightweight-histogram-hash-v1'}
@app.post('/embed')
def encoding(body:Embed,x_service_token:str|None=Header(None)):
    verify(x_service_token)
    try: return embed(body.text,body.images)
    except ValueError as e: raise HTTPException(422,str(e))
@app.post('/rank')
def ranking(body:Rank,x_service_token:str|None=Header(None)):
    verify(x_service_token)
    return rank(body.source,body.candidates)

# Private object-store gateway: only the core can access objects.
import re
from fastapi import Request, Response
from functools import lru_cache
@lru_cache(maxsize=1)
def store():
    import boto3
    from botocore.config import Config
    client=boto3.client('s3',endpoint_url=os.getenv('S3_ENDPOINT') or None,config=Config(signature_version='s3v4',s3={'addressing_style':os.getenv('S3_URL_STYLE','path')}))
    bucket=os.getenv('S3_BUCKET','reclaim-images')
    if os.getenv('S3_AUTO_CREATE','false')=='true':
        try: client.head_bucket(Bucket=bucket)
        except Exception: client.create_bucket(Bucket=bucket)
    return client,bucket
def object_key(key,token):
    verify(token)
    if not re.fullmatch(r'[a-f0-9-]{36}\.jpg',key): raise HTTPException(400,'Invalid key')
@app.put('/objects/{key}')
async def put_object(key:str,request:Request,x_service_token:str|None=Header(None)):
    object_key(key,x_service_token);data=await request.body()
    if len(data)>5_000_000 or not data.startswith(b'\xff\xd8'): raise HTTPException(400,'Invalid image')
    c,b=store();c.put_object(Bucket=b,Key=key,Body=data,ContentType='image/jpeg');return {'ok':True}
@app.get('/objects/{key}')
def get_object(key:str,x_service_token:str|None=Header(None)):
    object_key(key,x_service_token);c,b=store();result=c.get_object(Bucket=b,Key=key)
    return Response(result['Body'].read(),media_type='image/jpeg')
@app.delete('/objects/{key}')
def delete_object(key:str,x_service_token:str|None=Header(None)):
    object_key(key,x_service_token);c,b=store();c.delete_object(Bucket=b,Key=key);return {'ok':True}

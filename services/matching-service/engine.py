"""Ranking functions and CPU encoders. Lightweight mode is explicitly non-neural."""
import base64, hashlib, heapq, io, math, os, re
from functools import lru_cache
import numpy as np
from PIL import Image

WEIGHTS = dict(image=.40,text=.25,location=.15,time=.10,attributes=.10)
WEIGHTS = {k:float(os.getenv('WEIGHT_'+k.upper(),v)) for k,v in WEIGHTS.items()}
if any(v<0 for v in WEIGHTS.values()) or sum(WEIGHTS.values()) <= 0:
    raise ValueError('Invalid ranking weights')
MODE=os.getenv('ENCODER_MODE','lightweight')
CLIP_REV=os.getenv('CLIP_REVISION','3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268')
MINILM_REV=os.getenv('MINILM_REVISION','1110a243fdf4706b3f48f1d95db1a4f5529b4d41')
RADIUS=float(os.getenv('MATCH_RADIUS_KM','25'))
DAYS=float(os.getenv('MATCH_DECAY_DAYS','14'))

def unit(v):
    a=np.array(v,dtype=np.float64); norm=np.linalg.norm(a)
    return (a/norm if norm else a).tolist()

def cosine(a,b):
    if not a or not b or len(a)!=len(b): return None
    return float(np.clip(np.dot(unit(a),unit(b)),0,1))

def norm(s):
    return ' '.join(re.findall(r'[\w]+',str(s or '').lower()))

def edit_distance(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        curr=[i]
        for j,y in enumerate(b,1): curr.append(min(curr[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=curr
    return prev[-1]

def hashed_text(s):
    s=norm(s)
    v=np.zeros(384)
    for token in s.split()+['#'+s[i:i+3] for i in range(max(0,len(s)-2))]:
        v[int.from_bytes(hashlib.blake2b(token.encode(),digest_size=4).digest(),'big')%384]+=1
    return unit(v)

def visual(im):
    a=np.asarray(im.convert('RGB').resize((64,64)),dtype=float)/255
    v=[]
    for c in range(3): v.extend(np.histogram(a[:,:,c],bins=16,range=(0,1),density=False)[0]/4096)
    # spatial color summaries plus simple edge features, not semantic image embeddings
    for y in range(8):
        for x in range(8):
            patch=a[y*8:(y+1)*8,x*8:(x+1)*8]; v.extend(patch.mean(axis=(0,1))); v.extend(patch.std(axis=(0,1)))
    v.extend([0.]*(512-len(v)))
    return unit(v)

@lru_cache(maxsize=1)
def models():
    from sentence_transformers import SentenceTransformer
    from transformers import CLIPModel, CLIPProcessor
    return (SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2',device='cpu',revision=MINILM_REV),
            CLIPModel.from_pretrained('openai/clip-vit-base-patch32',revision=CLIP_REV).eval(),
            CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32',revision=CLIP_REV,use_fast=False))

def embed(text, images):
    ims=[]
    for data in images:
        data=base64.b64decode(data,validate=True)
        if len(data)>5_000_000: raise ValueError('Image too large')
        with Image.open(io.BytesIO(data)) as im:
            if im.width*im.height>20_000_000: raise ValueError('Image dimensions too large')
            ims.append(im.convert('RGB').resize((224,224)))
    if MODE=='neural':
        import torch
        st, model, processor=models()
        t=st.encode(text,normalize_embeddings=True).tolist()
        with torch.inference_mode():
            iv=model.get_image_features(**processor(images=ims,return_tensors='pt')) if ims else []
        return dict(text=t,images=[unit(v.tolist()) for v in iv],model='clip-vit-b32@'+CLIP_REV+'+minilm-l6-v2@'+MINILM_REV)
    if MODE!='lightweight': raise ValueError('Unknown encoder mode')
    return dict(text=hashed_text(text),images=[visual(im) for im in ims],model='lightweight-histogram-hash-v1')

def distance(a,b):
    p,q=map(math.radians,[a['lat'],b['lat']]); d=q-p; l=math.radians(b['lon']-a['lon'])
    h=math.sin(d/2)**2+math.cos(p)*math.cos(q)*math.sin(l/2)**2
    return 6371*2*math.asin(math.sqrt(min(1,h)))

def rank_pair(a,b):
    if a['type']==b['type'] or a['category']!=b['category']: return None
    km=distance(a,b)
    if km>RADIUS: return None
    lost,found=(a,b) if a['type']=='LOST' else (b,a)
    days=(found['time']-lost['time'])/86400000
    if days < -1 or days>90: return None
    ea,eb=a['embedding'],b['embedding']
    if ea['model']!=eb['model']: return None
    image=max((cosine(x,y) for x in ea['images'] for y in eb['images']),default=None)
    text=cosine(ea['text'],eb['text'])
    aa,bb=norm(a['title'])[:100],norm(b['title'])[:100]
    fuzzy=1-edit_distance(aa,bb)/max(1,len(aa),len(bb))
    text=max(text or 0,.75*fuzzy)
    attrs={k: norm(a.get(k))==norm(b.get(k)) for k in ['brand','color','category'] if norm(a.get(k)) and norm(b.get(k))}
    components=dict(image=image,text=text,location=math.exp(-km/max(.1,RADIUS/3)),time=math.exp(-abs(days)/max(.1,DAYS)),attributes=sum(attrs.values())/len(attrs) if attrs else None)
    used={k:v for k,v in components.items() if v is not None and WEIGHTS[k]>0}
    score=sum(WEIGHTS[k]*v for k,v in used.items())/sum(WEIGHTS[k] for k in used)
    return dict(id=b['id'],score=round(score,4),components=components,distanceKm=round(km,2),days=round(days,2),
        explanation=f"Reported within {km:.1f} km; "+', '.join(k+' matches' if v else k+' differs' for k,v in attrs.items())+('. No image comparison available.' if image is None else f'. Visual similarity {image:.0%}.'))

def rank(a, candidates, k=20):
    seen=set(); heap=[]
    for b in candidates:
        if b['id'] in seen or b['id']==a['id']: continue
        seen.add(b['id']); r=rank_pair(a,b)
        if r is None: continue
        entry=(r['score'],r['id'],r)
        if len(heap)<k: heapq.heappush(heap,entry)
        elif entry[:2]>heap[0][:2]: heapq.heapreplace(heap,entry)
    return [e[2] for e in sorted(heap,reverse=True)]

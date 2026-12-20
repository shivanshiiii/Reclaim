"""Reproducible synthetic benchmark; no claims about real-world accuracy."""
import argparse,sys,random,io,base64,json,time,platform,statistics
from pathlib import Path
from PIL import Image,ImageDraw,ImageEnhance
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'services/matching-service'))
from engine import embed,rank,cosine,norm,MODE
CATS=['Electronics','Wallets & bags','Keys','Books','Accessories']
COLORS=[('teal','#226b65'),('brown','#855b37'),('red','#b84b41'),('blue','#456ca3'),('black','#34373b'),('green','#55794c')]
NAMES=['headphones','satchel','keyring','notebook','watch']
def photo(item,variant=0):
    rng=random.Random(item*31+variant);kind=item%5;color=COLORS[(item//5)%6][1]
    im=Image.new('RGB',(320,240),rng.choice(['#dfd8c9','#e2e8e2','#d4cec9','#d4dde6']));d=ImageDraw.Draw(im);x=rng.randint(-10,10);y=rng.randint(-10,10)
    if kind==0:
        d.arc((75+x,30+y,245+x,195+y),180,360,fill=color,width=22)
        d.rounded_rectangle((65+x,112+y,110+x,202+y),10,fill=color);d.rounded_rectangle((210+x,112+y,255+x,202+y),10,fill=color)
    elif kind==1:
        d.rounded_rectangle((62+x,75+y,258+x,208+y),15,fill=color);d.arc((95+x,28+y,225+x,125+y),180,360,fill=color,width=12);d.rectangle((140+x,120+y,180+x,145+y),fill='#b9a88c')
    elif kind==2:
        d.ellipse((100+x,45+y,169+x,114+y),outline='#858b88',width=9);d.rounded_rectangle((122+x,98+y,157+x,203+y),7,fill='#929b98');d.rectangle((151+x,165+y,180+x,185+y),fill='#929b98');d.ellipse((150+x,72+y,220+x,145+y),fill=color)
    elif kind==3:
        d.rounded_rectangle((94+x,28+y,226+x,211+y),5,fill=color);d.line((111+x,34+y,111+x,204+y),fill='#ded9d0',width=3);d.rectangle((125+x,65+y,200+x,94+y),fill='#e8dfd1')
    else:
        d.rounded_rectangle((142+x,18+y,179+x,222+y),10,fill=color);d.ellipse((110+x,73+y,210+x,173+y),fill='#333b3c',outline='#a9b4b0',width=5);d.line((160+x,122+y,160+x,90+y),fill='white',width=3)
    # distinctive small sticker, variations in angle and illumination
    d.ellipse((190+x+(item%3)*4,150+y,205+x+(item%3)*4,165+y),fill=('#eccb6a' if item%2 else '#e2dcdc'))
    if variant: im=ImageEnhance.Brightness(im.rotate(rng.randint(-8,8),fillcolor='#d7d5d0')).enhance(rng.uniform(.75,1.15))
    buf=io.BytesIO();im.save(buf,format='JPEG',quality=88);return buf.getvalue()
def listing(i,kind,variant):
    color=COLORS[(i//5)%6][0];name=NAMES[i%5];category=CATS[i%5];title=f'{color} {name}' if variant==0 else f'{name} in {color} shade'
    return dict(id=f'{kind}-{i}',type=kind,title=title,category=category,color=color,brand=f'Studio {i%4}',
      text=f'{title} {category} Studio {i%4} small sticker',lat=28.61+((i%4)*.005),lon=77.21+((i%3)*.005),time=1700000000000+variant*3600000)
def main():
    p=argparse.ArgumentParser();p.add_argument('--pairs',type=int,default=40);p.add_argument('--output',default='benchmarks/results/evaluation.json');args=p.parse_args()
    n=args.pairs;records=[];timing=[]
    for i in range(n):
        for variant,kind in enumerate(['LOST','FOUND']):
            a=listing(i,kind,variant);t=time.perf_counter();a['embedding']=embed(a['text'],[] if i%9==0 and variant else [base64.b64encode(photo(i,variant)).decode()]);timing.append((time.perf_counter()-t)*1000);records.append(a)
    lost=records[::2];found=records[1::2];split=int(n*.25);results={};raw=[]
    for mode in ['keyword','image','text','multimodal']:
        hits=rr=p5=0;latencies=[];total=n-split
        for i,a in enumerate(lost[split:],split):
            # evaluation subset only; same-category hard negatives
            pool=[b for b in found[split:] if a['category']==b['category']]
            t=time.perf_counter()
            if mode=='multimodal': ids=[x['id'] for x in rank(a,pool,k=5)]
            else:
                def key(b):
                    if mode=='keyword':return len(set(norm(a['text']).split())&set(norm(b['text']).split()))
                    if mode=='text':return cosine(a['embedding']['text'],b['embedding']['text']) or 0
                    return max((cosine(v,w) for v in a['embedding']['images'] for w in b['embedding']['images']),default=0)
                ids=[b['id'] for b in sorted(pool,key=lambda b:(key(b),b['id']),reverse=True)[:5]]
            latencies.append((time.perf_counter()-t)*1000);target='FOUND-'+str(i);position=ids.index(target)+1 if target in ids else None
            if position:hits+=1;rr+=1/position;p5+=int(position<=5)/5
            raw.append(dict(mode=mode,query=a['id'],top5=ids,rank=position))
        results[mode]={'precision_at_5':p5/total,'recall_at_5':hits/total,'mrr_at_5':rr/total,'rank_latency_p50_ms':float(np.percentile(latencies,50)),'rank_latency_p95_ms':float(np.percentile(latencies,95))}
    output=dict(encoder=MODE,model=records[0]['embedding']['model'],pairs=n,unused_tuning_pairs=split,evaluation_pairs=n-split,platform=platform.platform(),python=platform.python_version(),embedding_p50_ms=float(np.percentile(timing,50)),embedding_p95_ms=float(np.percentile(timing,95)),metrics=results,raw=raw,limitations='Procedurally drawn items, correlated attributes, same-category candidate pool; not real-world or ANN performance.')
    Path(args.output).parent.mkdir(parents=True,exist_ok=True);Path(args.output).write_text(json.dumps(output,indent=2));print(json.dumps({k:v for k,v in output.items() if k!='raw'},indent=2))
if __name__=='__main__':main()

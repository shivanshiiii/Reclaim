"""Opt-in demo seed with generated synthetic images. Run after stack startup."""
import os,time,sys,uuid
import httpx
from evaluate import photo,CATS,COLORS,NAMES
base=os.getenv('BASE_URL','http://localhost:8080')+'/api/v1'
accounts=[('Demo finder','finder@reclaim.test'),('Demo owner','owner@reclaim.test')]
clients=[]
for name,email in accounts:
    c=httpx.Client(base_url=base,timeout=25,trust_env=False)
    r=c.post('/auth/register',json={'name':name,'email':email,'password':'ReclaimDemo123!'})
    if r.status_code==409:r=c.post('/auth/login',json={'email':email,'password':'ReclaimDemo123!'})
    r.raise_for_status();c.headers['Authorization']='Bearer '+r.json()['accessToken'];clients.append(c)
for i in range(5):
    for variant,kind in enumerate(['LOST','FOUND']):
        c=clients[variant];color=COLORS[(i*3)%6][0];title=f'{color.title()} {NAMES[i]}'
        payload=dict(type=kind,title='Demo: '+title,category=CATS[i],color=color,brand='Studio',description=f'Synthetic demonstration: {title}, small sticker.',area=['Campus library','North gate','Metro station','Community park','Student center'][i],lat=28.61+i*.01,lon=77.21,time=int(time.time()*1000)-86400000*(i+1)+variant*3600000,verification='Demo distinguishing detail')
        r=c.post('/listings',json=payload);r.raise_for_status();lid=r.json()['id']
        up=c.post('/listings/'+lid+'/images',files={'file':('example.jpg',photo(i+5*(i*3%6),variant),'image/jpeg')});up.raise_for_status()
print('Created 10 clearly labeled synthetic demo listings. Demo is for local development only.')

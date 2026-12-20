"""Real HTTP vertical slice. Run against an isolated development database."""
import time, uuid, io, os, json
from concurrent.futures import ThreadPoolExecutor
import httpx
from PIL import Image, ImageDraw
BASE=os.getenv('BASE_URL','http://127.0.0.1:8080')+'/api/v1'
def check(r,status=200):
    assert r.status_code==status,(r.status_code,r.text)
    return r.json()
def client(name):
    c=httpx.Client(base_url=BASE,timeout=30,trust_env=False)
    result=check(c.post('/auth/register',json={'name':name,'email':uuid.uuid4().hex+'@example.test','password':'reclaim-demo-123'}))
    c.headers['Authorization']='Bearer '+result['accessToken']
    return c,result['user']['id']
def listing(kind):
    return {'type':kind,'title':'Teal canvas satchel','description':'Teal canvas shoulder satchel with silver buckle','category':'Wallets & bags','brand':'Studio','color':'Teal','lat':28.61391,'lon':77.209021,'area':'Demo campus plaza','time':int(time.time()*1000)-1000,'verification':'Private serial AR-123'}
def photo():
    im=Image.new('RGB',(640,420),'#ded7cc');d=ImageDraw.Draw(im);d.rounded_rectangle((110,95,530,350),30,fill='#186358');d.arc((200,20,440,180),180,360,fill='#186358',width=24);d.rectangle((285,185,355,240),fill='#ccc7b0');buf=io.BytesIO();im.save(buf,'JPEG');return buf.getvalue()
def run():
    a,aid=client('Lost owner');b,bid=client('Finder');c,cid=client('Other claimant')
    l=check(a.post('/listings',json=listing('LOST')));f=check(b.post('/listings',json=listing('FOUND')))
    assert l['lat']==28.61 and l['lon']==77.21 and 'verification' not in l
    assert check(a.get('/listings/'+l['id']+'/private'))['verification']=='Private serial AR-123'
    check(c.get('/listings/'+l['id']+'/private'),403)
    assert len(check(a.get('/listings',params={'lat':28.61,'lon':77.21,'radius':1,'q':'satchel'})))>=2
    assert check(a.get('/listings',params={'lat':0,'lon':0,'radius':1,'q':'satchel'}))==[]
    check(c.post('/listings/'+l['id']+'/images',files={'file':('bad.jpg',b'invalid','image/jpeg')}),403)
    check(a.post('/listings/'+l['id']+'/images',files={'file':('bad.jpg',b'invalid','image/jpeg')}),400)
    for user,item in [(a,l),(b,f)]: check(user.post('/listings/'+item['id']+'/images',files={'file':('satchel.jpg',photo(),'image/jpeg')}))
    started=time.perf_counter()
    matches=[]
    for _ in range(100):
        matches=check(a.get('/listings/'+l['id']+'/matches'))
        if matches and any(x['breakdown']['components']['image'] is not None for x in matches):break
        time.sleep(.5)
    assert matches and matches[0]['breakdown']['components']['image'] is not None,matches
    elapsed=time.perf_counter()-started
    assert check(a.get('/notifications'))
    claim=check(a.post('/listings/'+f['id']+'/claims',json={'evidence':'AR-123'}))
    claim2=check(c.post('/listings/'+f['id']+'/claims',json={'evidence':'Wrong'}))
    check(c.get('/claims/'+claim['id']),403);check(c.get('/conversations/'+claim['id']+'/messages'),403)
    check(c.get('/listings/'+l['id']+'/matches'),403)
    check(a.post('/conversations/'+claim['id']+'/messages',json={'body':'I can meet at the campus desk.'}))
    assert check(b.get('/conversations/'+claim['id']+'/messages'))[0]['body'].startswith('I can meet')
    with ThreadPoolExecutor(max_workers=2) as ex:
        results=list(ex.map(lambda i:b.post('/claims/'+i+'/approve',json={}),[claim['id'],claim2['id']]))
    assert sorted(r.status_code for r in results)==[200,409],[(r.status_code,r.text) for r in results]
    winner=claim if results[0].status_code==200 else claim2
    check(b.post('/claims/'+winner['id']+'/complete',json={}))
    assert check(b.get('/listings/'+f['id']))['status']=='RETURNED'
    new=check(a.post('/auth/refresh',json={}))
    assert new['accessToken']
    a.headers['Authorization']='Bearer '+new['accessToken']
    check(a.get('/me'))
    result={'status':'passed','encoder':os.getenv('ENCODER_MODE','lightweight'),'match_wait_seconds':round(elapsed,3),'match_score':matches[0]['score'],'checks':['register 3 accounts','create opposite listings','coordinate rounding and verification privacy','private details authorization','radius and text search','invalid and unauthorized image upload','actual image ranking','notification','claim privacy','match privacy','participant messaging','concurrent approval conflict','return','refresh and profile']}
    print(json.dumps(result,indent=2));return result
if __name__=='__main__':run()

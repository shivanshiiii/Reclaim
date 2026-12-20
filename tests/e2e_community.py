"""Integration coverage for the expanded workflow. Use an isolated test database only."""
from e2e_api import client, check, listing, photo, BASE
import httpx
from concurrent.futures import ThreadPoolExecutor

def run():
    a, aid = client('Claimant')
    b, bid = client('Finder')
    c, cid = client('Independent claimant')
    l = check(a.post('/listings', json=listing('LOST')))
    f = check(b.post('/listings', json=listing('FOUND')))
    assert isinstance(l['expiresAt'], int)
    claim = check(a.post('/listings/'+f['id']+'/claims',json={'evidence':'AR-123','lostId':l['id']}))
    claim_id = claim['id']
    assert check(b.get('/claims/'+claim_id))['riskScore'] == 25
    assert 'riskScore' not in check(a.get('/claims/'+claim_id))
    assert check(b.post('/claims/'+claim_id+'/review',json={}))['status']=='UNDER_REVIEW'
    check(a.post('/claims/'+claim_id+'/review',json={}),403)
    uploaded = check(a.post('/claims/'+claim_id+'/evidence',files={'file':('proof.jpg',photo(),'image/jpeg')}))
    path=uploaded['url'].removeprefix('/api/v1')
    assert b.get(path).status_code==200 and b.get(path).headers['content-type'].startswith('image/jpeg')
    check(c.get(path),403)
    assert httpx.get(BASE+path,trust_env=False).status_code==401
    assert check(a.get('/claims/'+claim_id))['files']==[uploaded['url']]
    check(a.post('/conversations/'+claim_id+'/typing',json={}))
    assert check(b.get('/conversations/'+claim_id+'/typing'))['typing']
    check(a.post('/conversations/'+claim_id+'/messages',json={'body':'I have the original receipt.'}))
    assert next(r for r in check(b.get('/conversations')) if r['id']==claim_id)['unread']==1
    assert check(b.get('/conversations/'+claim_id+'/messages'))[0]['read_at']
    assert check(a.get('/conversations/'+claim_id+'/messages'))[0]['read_at']
    assert next(r for r in check(b.get('/conversations')) if r['id']==claim_id)['unread']==0
    assert check(b.patch('/me',json={'preferences':{'messages':False}}))['preferences']['messages'] is False
    check(b.patch('/notifications/read-all',json={}))
    check(a.post('/conversations/'+claim_id+'/messages',json={'body':'I can meet at reception.'}))
    assert all(n['read'] for n in check(b.get('/notifications')))
    other=check(c.post('/listings/'+f['id']+'/claims',json={'evidence':'Different details'}))
    # Concurrent contenders include reviewed claim; single approved claim invariant.
    with ThreadPoolExecutor(max_workers=2) as ex:
        results=list(ex.map(lambda i:b.post('/claims/'+i+'/approve',json={}),[claim_id,other['id']]))
    assert sorted(x.status_code for x in results)==[200,409],[(x.status_code,x.text) for x in results]
    winner=claim_id if results[0].status_code==200 else other['id']
    check(b.post('/claims/'+winner+'/complete',json={}))
    assert check(b.get('/listings/'+f['id']))['status']=='RETURNED'
    if winner==claim_id:assert check(a.get('/listings/'+l['id']))['status']=='RETURNED'
    # Ensure linked return deterministic even if other contender won race.
    if winner!=claim_id:
        second=check(b.post('/listings',json=listing('FOUND')))
        linked=check(a.post('/listings/'+second['id']+'/claims',json={'evidence':'My serial is AR-123','lostId':l['id']}))
        check(b.post('/claims/'+linked['id']+'/approve',json={}))
        check(b.post('/claims/'+linked['id']+'/complete',json={}))
        assert check(a.get('/listings/'+l['id']))['status']=='RETURNED'
    check(c.get('/admin/metrics'),403)
    print('PASS: expiration timestamp, private evidence upload/auth, UNDER_REVIEW, claim risk visibility, typing, unread/read receipts, preferences, notification read-all, concurrent approval, linked return, admin access')
if __name__=='__main__':run()

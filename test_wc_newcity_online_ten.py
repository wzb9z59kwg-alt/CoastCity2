"""Ten concurrent authenticated online clients against the actual game server.
Measures loopback transport only, not ten rendered GPU clients or device FPS.
"""
import concurrent.futures, json, os, secrets, statistics, tempfile, threading, time, urllib.error, urllib.request
with tempfile.TemporaryDirectory() as d:
    os.environ['COAST_ACCOUNT_DB']=os.path.join(d,'accounts.sqlite3')
    import server
    host=server.LobbyServer(('127.0.0.1',0),server.Handler)
    thread=threading.Thread(target=host.serve_forever,daemon=True);thread.start()
    root='http://127.0.0.1:'+str(host.server_port)
    prefix='/ccsv/api/wc-new-city/online/'
    def request(path,data=None,want=200):
        req=urllib.request.Request(root+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'} if data is not None else {})
        try:res=urllib.request.urlopen(req,timeout=25)
        except urllib.error.HTTPError as ex:res=ex
        with res:
            body=res.read();assert res.status==want,(path,res.status,body[:200]);return json.loads(body)
    try:
        meta=request('/ccsv/api/wc-new-city/meta');rv=meta['online']['revision'];assert meta['report']['buildings']==7314
        x,z=meta['spawn'];names=['qa_ten_'+str(i) for i in range(10)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
            def join(i):
                account=request('/ccsv/api/account/register',{'name':names[i],'password':'Qa!passWord123'})['account_token']
                return request(prefix+'join',{'account_token':account,'joinNonce':secrets.token_hex(16),'revision':rv})
            joined=list(pool.map(join,range(10)))
            assert len({q['slot'] for q in joined})==len({q['token'] for q in joined})==10
            assert all(q['world']=='newcity' and q['revision']==rv and q['max']==30 for q in joined)
            # Different actors use distinct metric coordinates; all are within the actual map bounds.
            def pose(i,step):return (x+i*3+step*.5,z+i*2+step*.25)
            def state(i,step):
                px,pz=pose(i,step);start=time.perf_counter()
                r=request(prefix+'state',{'token':joined[i]['token'],'revision':rv,'x':px,'z':pz,'heading':123,'v':4,'alt':0,'drive':False,'avatar':(3,4,6)[i%3],'carModel':None,'carTint':None})
                delay=(time.perf_counter()-start)*1000
                assert r['world']=='newcity' and r['revision']==rv and r['count']==10 and r['max']==30
                assert r['self']['name']==names[i] and (r['self']['x'],r['self']['z'])==(px,pz)
                return r,delay
            # Warm initial presence, then ten real simultaneous polling loops.
            list(pool.map(lambda i:state(i,0),range(10)));barrier=threading.Barrier(10,timeout=20)
            def poll(i):
                times=[]
                for step in range(1,11):
                    barrier.wait();time.sleep(.12)
                    r,ms=state(i,step);times.append(ms)
                    assert {p['name'] for p in r['peers']}==set(names)-{names[i]}
                    assert len({p['slot'] for p in r['peers']})==9
                    for p in r['peers']:
                        j=names.index(p['name']);assert (p['x'],p['z']) in (pose(j,step-1),pose(j,step))
                return times
            timings=[ms for row in pool.map(poll,range(10)) for ms in row]
            # A synchronized final snapshot proves every client sees the same final position of all others.
            time.sleep(.15)
            final=list(pool.map(lambda i:state(i,10),range(10)))
            for i,(r,_) in enumerate(final):
                assert len(r['peers'])==9
                for p in r['peers']:assert (p['x'],p['z'])==pose(names.index(p['name']),10)
            assert not server.MIAMI_PLAYERS and not server.PLAYERS and len(server._NEWCITY_LOBBY.players)==10
            request('/ccsv/api/miami/state',{'token':joined[0]['token']},403)
            request('/api/wc-new-city/online/state',{'token':joined[0]['token']},403)
            list(pool.map(lambda q:request(prefix+'leave',{'token':q['token']}),joined));assert not server._NEWCITY_LOBBY.players
        print('PASS ten authenticated concurrent New City clients: all ten see nine distinct peers, 100 concurrent state polls + ten final snapshots, no dropped/cross-world players; all leave. Loopback transport p50 %.2f ms p95 %.2f ms max %.2f ms'%(statistics.median(timings),statistics.quantiles(timings,n=20)[18],max(timings)))
    finally:host.shutdown();host.server_close();thread.join(timeout=3)

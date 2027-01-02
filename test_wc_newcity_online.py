"""Actual generated main/peaceful source and HTTP lobby, two local accounts."""
import json, os, re, secrets, tempfile, threading, time, urllib.error, urllib.request
with tempfile.TemporaryDirectory() as d:
    os.environ['COAST_ACCOUNT_DB']=os.path.join(d,'accounts.sqlite3')
    import server
    import wc_newcity_online as online
    # Reproduce the actual native browser's >18-second first-frame delay without sleeping.
    clock=[100.0]
    local=online.Lobby(lambda token:token,{},lambda:((-100,100,-100,100),(0,0)),lambda:'rev',lambda:clock[0])
    joininfo={'account_token':'cold','joinNonce':'a'*32,'revision':'rev'}
    code,cold=local.process('join',joininfo);assert code==200
    clock[0]+=120
    pose={'token':cold['token'],'revision':'rev','x':0,'z':0,'heading':0,'v':0,'alt':0,'drive':False}
    assert local.process('state',pose)[0]==200,'cold initial render within 120s retains valid session'
    clock[0]+=44;assert local.process('state',pose)[0]==200,'active player survives transient frame delay'
    clock[0]+=46;assert local.process('state',pose)[0]==403,'eventually stale connected player removed'
    code,cold2=local.process('join',joininfo);assert code==200
    clock[0]+=181;assert local.process('state',dict(pose,token=cold2['token']))[0]==403,'pending join bounded at 180s'
    print('PASS startup grace: 120s first state, 44s transient active delay, bounded expiry')
    host=server.LobbyServer(('127.0.0.1',0),server.Handler)
    thread=threading.Thread(target=host.serve_forever,daemon=True);thread.start()
    root='http://127.0.0.1:'+str(host.server_port)
    def request(path,data=None):
        req=urllib.request.Request(root+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'} if data is not None else {})
        try:res=urllib.request.urlopen(req,timeout=40)
        except urllib.error.HTTPError as ex:res=ex
        with res:return res.status,res.read()
    def api(path,data=None,want=200):
        code,raw=request(path,data);assert code==want,(path,code,raw[:200]);return json.loads(raw)
    try:
        meta=api('/ccsv/api/wc-new-city/meta');rv=meta['online']['revision'];assert rv==online.map_revision() and len(rv)==64 and meta['online']['available']
        assert meta['report']['buildings']==7314 and len(meta['overviewMap']['land'])==1 and meta['airport'] is None and not meta['landmarks']
        x,z=meta['spawn'];tx,tz=int(x//512),int(z//512)
        first=api(f'/ccsv/api/wc-new-city/tile/14/{tx}/{tz}');assert first['houses']
        h1=request('/ccsv/?world=newcity')[1];assert b'/ccsv/engine/' in h1
        h2=server.HTML;assert b'/ccsv/api/wc-new-city/online/' in h2 and b'wcNewcityOnlineReady' in h2 and b'geoNewCity&&source.disabled' in h2
        assert b'/api/wc-new-city/online/' not in server._FAMILY_FULL_HTML
        api('/api/wc-new-city/online/join',{},403)
        api('/ccsv/api/wc-new-city/online/join',{'revision':rv,'joinNonce':'a'*32},403)
        a=api('/ccsv/api/account/register',{'name':'qa_sv_alpha','password':'Qa!passWord123'})['account_token']
        b=api('/ccsv/api/account/register',{'name':'qa_sv_beta','password':'Qa!passWord456'})['account_token']
        pre='/ccsv/api/wc-new-city/online/'
        def join(token,nonce=None,revision=rv,want=200):return api(pre+'join',{'account_token':token,'joinNonce':nonce or secrets.token_hex(16),'revision':revision},want)
        A=join(a,'a'*32);assert join(a,'a'*32)['token']==A['token'];join(a,'c'*32,want=409)
        join(b,'b'*32,revision='wrong',want=409)
        B=join(b,'b'*32);assert A['world']==B['world']=='newcity' and A['revision']==B['revision']==rv and B['count']==2
        assert A['slot']!=B['slot']
        def state(token,px=x,pz=z,drive=False,model=None,tint=None,v=0,want=200):
            time.sleep(.065);return api(pre+'state',dict(token=token,revision=rv,x=px,z=pz,heading=123.,v=v,alt=0.,drive=drive,avatar=3,carModel=model,carTint=tint),want)
        ta,tb=A['token'],B['token'];assert not state(ta)['peers']
        one=state(tb,x+2,z+1);assert one['peers'][0]['x']==x and one['peers'][0]['z']==z
        two=state(ta,x+3,z+2);assert two['peers'][0]['x']==x+2 and two['peers'][0]['z']==z+1
        three=state(tb,x+4,z+3);assert three['peers'][0]['x']==x+3 and three['peers'][0]['z']==z+2
        state(ta,meta['range'][1]+1,z,want=400);state(ta,float('nan'),z,want=400)
        # The real 61 authored car catalog controls remote source and exact seat capacity.
        model=next(k for k,v in server._wcAuthorCarFits.items() if v.get('seatCount',0)>=3)
        driver=state(ta,x+3,z+2,True,model,[.2,.3,.4])['self'];vid=driver['vehicleId'];assert driver['drive'] and driver['carModel']==model
        seen=state(tb,x+4,z+3)['peers'][0];assert seen['vehicleId']==vid and seen['carTint']==[.2,.3,.4]
        rider=api(pre+'seat',dict(token=tb,revision=rv,op='board',vehicleId=vid))['self'];assert rider['seat']=='passenger' and rider['seatIndex']==1
        state(ta,x+10,z+15,True,model,[.2,.3,.4],6)
        follow=state(tb,x+100,z+100)['self'];assert follow['x']==x+10 and follow['z']==z+15 and follow['seat']=='passenger'
        api(pre+'seat',dict(token=tb,revision=rv,op='leave',vehicleId=vid),409)
        state(ta,x+10,z+15,True,model,[.2,.3,.4],0)
        assert api(pre+'seat',dict(token=tb,revision=rv,op='leave',vehicleId=vid))['self']['seat']=='foot'
        api('/ccsv/api/miami/state',dict(token=ta,lon=-80.1,lat=25.7),403)
        api('/ccsv/api/state',dict(token=ta,state={}),403)
        assert not server.MIAMI_PLAYERS and not server.PLAYERS
        api(pre+'leave',{'token':ta});api(pre+'leave',{'token':tb});assert not server._NEWCITY_LOBBY.players
        print('PASS actual HTTP, two accounts same 7314-building map revision, bidirectional metric movement, source vehicle and rider following, revision/bounds/edition/lobby isolation, leave')
    finally:host.shutdown();host.server_close();thread.join(timeout=3)

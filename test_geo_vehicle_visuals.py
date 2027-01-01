import json,gzip,threading,urllib.request,math,time,re
from pathlib import Path
import server
server.MIAMI_PLAYERS.clear();server.coast_accounts.identity=lambda t:t if t in {'A','B','C','D','Old'} else None
orig=server.time.monotonic;seq=iter(range(100,9999));server.time.monotonic=lambda:next(seq)*.15
try:
 def call(action,**d):
  code,result=server.miami_process(action,d);assert code==200,(action,code,result);return result
 A=call('join',account_token='A')['token'];B=call('join',account_token='B')['token'];C=call('join',account_token='C')['token'];D=call('join',account_token='D')['token'];old=call('join',account_token='Old')['token']
 a=call('state',token=A,lon=-80.13,lat=25.78,heading=22,v=0,drive=True,avatar=3,carModel='luxury',carTint=[.24,.42,.67])['self'];vid=a['vehicleId'];assert a['seat']=='driver' and a['seatIndex']==0 and a['avatar']==3 and a['carModel']=='luxury' and a['carTint']==[.24,.42,.67]
 for i,t in enumerate([B,C,D],1):
  r=call('state',token=t,lon=-80.13,lat=25.78,heading=0,v=0,drive=False,avatar=[6,4,3][i-1])['self'];assert r['avatar']==[6,4,3][i-1]
  r=call('seat',token=t,op='board',vehicleId=vid)['self'];assert r['seatIndex']==i and r['seat']=='passenger' and r['vehicleId']==vid and r['carModel'] is None
 b=call('state',token=B,drive=True,avatar=4,carModel='hyper',carTint=[1,0,0])['self'];assert b['seat']=='passenger' and b['seatIndex']==1 and b['avatar']==4 and b['carModel'] is None
 a2=call('state',token=A,lon=-80.13,lat=25.78,heading=22,v=0,drive=True,avatar=999,carModel='bogus',carTint=[float('nan'),0,0])['self'];assert a2['avatar']==3 and a2['carModel']=='luxury' and a2['carTint']==[.24,.42,.67]
 o=call('state',token=old,lon=-80.13,lat=25.78,heading=0,v=0,drive=False);assert o['self']['avatar'] is None and o['self']['carModel'] is None
 ap=next(p for p in o['peers'] if p['slot']==a['slot']);assert ap['avatar']==3 and ap['carModel']=='luxury' and ap['carTint']==[.24,.42,.67]
 code,r=server.miami_process('seat',{'token':old,'op':'board','vehicleId':vid});assert code==409 and 'voll' in r['error']
 r=call('seat',token=B,op='leave',vehicleId=vid)['self'];assert r['seat']=='foot' and r['seatIndex']==-1 and r['avatar']==4
 call('leave',token=A);assert all(r['seat']=='foot' and r['seatIndex']==-1 for t,r in server.MIAMI_PLAYERS.items());server.MIAMI_PLAYERS.clear();print('PASS actual geographic lobby: 4 authoritative slots, source avatar/car key/tint broadcast, old client compatibility, invalid visuals rejected, rider identity/leave preserved')
finally:server.time.monotonic=orig
http=server.LobbyServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(http.server_port)
counts=json.loads(re.search(r'const wcMoreData=(\{.*?\});',Path('wc_more_vehicles.js').read_text()).group(1));total=0
for k,v in counts.items():
 path=f'/assets/wc-morecar-{k}-tiny-v1.bin';req=urllib.request.Request(base+path,headers={'Accept-Encoding':'gzip'});r=urllib.request.urlopen(req,timeout=10);data=r.read();assert r.status==200 and r.headers['Content-Encoding']=='gzip';raw=gzip.decompress(data);assert len(raw)==v[2]*3*14;total+=len(data);print(k,'actual HTTP 200 tiny original source triangles',v[2],len(data),'bytes')
for path in ['/?world=newcity','/peaceful?world=newcity','/api/wc-new-city/meta','/api/wc-new-city/tile/14/-1/0','/health']:
 r=urllib.request.urlopen(base+path,timeout=10);assert r.status==200;print(path,'200',len(r.read()))
http.shutdown();print('PASS actual HTTP all 8 tiny source cars',total,'compressed bytes, both game entry points, world tile and health')

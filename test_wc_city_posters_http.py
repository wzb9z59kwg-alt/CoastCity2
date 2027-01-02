"""Served, content-addressed poster asset and actual engine syntax/isolation."""
import os,re,tempfile,threading,urllib.request,urllib.error,subprocess,hashlib,json
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
 os.environ['COAST_ACCOUNT_DB']=os.path.join(d,'accounts.sqlite3')
 import server,wc_city_posters as posters
 server._release_http()
 assert len(server._RELEASE_CHECKS)==23 and all(x['status']=='pass' for x in server._RELEASE_CHECKS)
 host=server.LobbyServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=host.serve_forever,daemon=True);thread.start();origin='http://127.0.0.1:'+str(host.server_port)
 def req(path,data=None):
  q=urllib.request.Request(origin+path,data=None if data is None else json.dumps(data).encode(),headers={} if data is None else {'Content-Type':'application/json'})
  try:r=urllib.request.urlopen(q,timeout=60)
  except urllib.error.HTTPError as ex:r=ex
  with r:return r.status,r.headers,r.read()
 try:
  status,h,b=req('/ccsv'+posters.PATH);assert status==200 and h['Content-Type']=='image/webp' and b==posters.ASSET
  assert hashlib.sha256(b).hexdigest()==posters.MANIFEST['sha256']
  assert req(posters.PATH)[0]==404 and req('/ccsv/assets/wc-city-posters-0000000000000000.webp')[0]==404
  status,h,b=req('/ccsv/?world=newcity');assert status==200 and b'ccsv' in b
  main='';peace=''
  for route,mode in [('/ccsv/?world=newcity','main'),('/peaceful','family')]:
   status,h,body=req(route);assert status==200
   if mode=='family':assert h['X-Wurst-Peaceful']=='1'
   urls=re.findall(rb'<script[^>]+src=[\'"](.*?)[\'"]',body)
   assert len(urls)>=1,(route,urls)
   for i,link in enumerate(urls):
    url=link.decode();assert url.startswith('/ccsv/engine/' if mode=='main' else '/family-engine/'),url
    code,hd,js=req(url);assert code==200 and 'javascript' in hd['Content-Type'];assert hashlib.sha256(js).hexdigest() in url
    p=Path(d)/f'{mode}-{i}.js';p.write_bytes(js);subprocess.run(['node','--check',str(p)],check=True,capture_output=True,timeout=60)
    if mode=='main':main+=js.decode()
    else:peace+=js.decode()
  assert 'wcPosterBuildSteps' in main and '/ccsv'+posters.PATH in main and 'wcPosterDrawTile' not in peace and 'wc-city-posters' not in peace
  code,hd,meta=req('/ccsv/api/wc-new-city/meta');data=json.loads(meta);assert code==200 and data['report']['buildings']==7314 and data['report']['roads']==997 and data['online']['revision']
  assert req('/api/wc-new-city/meta')[0]==404
  code,hd,b=req('/ccsv/api/wc-new-city/online/join',{'account_token':'invalid','joinNonce':'a'*32,'revision':data['online']['revision']});assert code in (401,403),(code,b[:200])
  assert req('/api/wc-new-city/online/join',{})[0]==403
  print('PASS 23 release checks, real main/family engine HTTP hash and JS syntax, exact WebP bytes main permission, family asset isolation, 7314/997 online map and unauthenticated join rejected.')
 finally:host.shutdown();host.server_close();thread.join(timeout=3)

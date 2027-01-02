"""Actual north-up San Velora skyline revision and emitted source geometry."""
import collections, gzip, hashlib, json, math, re, statistics, subprocess, tempfile
from pathlib import Path
import wc_new_city_tiles as data
import wc_newcity_online as online
ROOT=Path(__file__).parent
base=json.loads((ROOT/'wc_new_city_layout.json').read_text());extension=json.load(gzip.open(ROOT/'wc_main_island_expansion.json.gz','rt'))
w=data.world();d=w.layout;meta=w.meta()
raw=base['lots']+extension['lots'];assert len(raw)==len(d['lots'])==7314
# Every original parcel, road, door, courtyard and source identity retained;
# only explicit skyline height and source facade profile may change.
assert d['nodes']==base['nodes']+extension['nodes'] and d['land']==extension['land']
assert d['courtyardPaths']==extension['courtyardPaths'] and d['newParks']==extension['parks']
for before,after in zip(raw,d['lots']):
 expected=dict(before)
 if expected['zone'] in ('airport','port'):expected['zone']='coastal'
 if expected.get('mission','')=='HARBOR OFFICE':expected['mission']='OSTPLATZ BÜRO'
 expected['height'],expected['asset_profile']=data.skyline_lot(expected)
 assert expected==after,(after['id'],'unexpected parcel mutation')
 if before['type']=='mission':assert after['height']==before['height'] and after['asset_profile']==before['asset_profile']
 assert after['height']>0 and (after['type']=='mission' or after['height']<=max(12,7.2*min(after['w'],after['d']))+.051)
 if after['height']>=26:assert after['asset_profile'] in ('office','apartment','hotel')
 if after.get('courtyard'):assert after['height']<=34.01
# North-up true coordinates: x to right, z down. Broad height distributions
# increase moving south-west while eastern residential/industrial stays low.
west=[statistics.median(l['height'] for l in d['lots'] if l['x']<-750 and lo<=l['z']<hi) for lo,hi in [(-2000,-500),(-500,300),(300,900),(900,2000)]]
assert west[0]<10 and west[1]>west[0]+5 and west[2]>west[1]+13 and west[3]>west[2]+6,west
north=[l for l in d['lots'] if l['z']<-500];sw=[l for l in d['lots'] if l['x']<-750 and l['z']>=900];east=[l for l in d['lots'] if l['x']>=-100 and l['z']>=900]
assert max(l['height'] for l in north)<=13.2 and statistics.median(l['height'] for l in east)<15
assert sum(l['height']>=80 for l in sw)>=45 and max(l['height'] for l in sw)>=125
assert len({l['height'] for l in sw})>100 and len({l['asset_profile'] for l in sw if l['height']>=80})==3
assert meta['report']['skyline']==w.skyline and w.skyline['maxHeight']==max(l['height'] for l in d['lots']) and w.skyline['towers80m']==sum(l['height']>=80 for l in d['lots'])
assert ['SKYLINE · SÜDWEST',-1080,1100] in meta['overviewMap']['labels']
# Actual map revision includes the modified tile source itself; same metadata
# and authoritative server/client revision. No separate unversioned overlay.
hashr=hashlib.sha256(b'ccsv-san-velora-online-v1\0')
for name in ('wc_new_city_layout.json','wc_main_island_expansion.json.gz','wc_new_city_tiles.py'):
 hashr.update(name.encode()+b'\0'+hashlib.sha256((ROOT/name).read_bytes()).digest())
assert online.map_revision()==hashr.hexdigest()==online.online_meta()['revision']
rows=[r for k in w.houses for r in w.tile(14,*k)['houses'] if r[7]]
assert len(rows)==len({r[9] for r in rows})==7314
for r in rows:
 l=d['lots'][r[9]];assert r[1:7]==[l['x'],l['z'],l['a'],l['w'],l['height'],l['d']] and r[9:12]==[l['id'],l['zone'],l['asset_profile']] and r[0] in w.details
print('PASS real map, exact footprints/doors/roads, north-to-SW median',west,'north max',w.skyline['northMaxHeight'],'SW towers80',sum(l['height']>=80 for l in sw),'map revision',online.map_revision(),flush=True)
if __name__=='__main__':
 import server
 with tempfile.TemporaryDirectory() as temp:
  q=Path(temp);fixture=q/'lots.json';fixture.write_text(json.dumps(rows))
  for name,html in (('main',server.HTML),('peace',server.PEACEFUL_HTML)):
   script=q/(name+'.js');script.write_bytes(next(js for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',html,re.S) if b'The large hand-drawn V14 world' in js))
   subprocess.run(['node','--check',str(script)],check=True)
   subprocess.run(['node',str(ROOT/'test_wc_skyline.cjs'),str(script),str(fixture)],cwd=ROOT,check=True)
   print(name,'actual emitted skyline geometry PASS',flush=True)
 server._release_http()

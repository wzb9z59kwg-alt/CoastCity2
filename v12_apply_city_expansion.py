"""Apply the audited additive expansion to a NEW world-data directory.
Original data is never overwritten. Paving, grass and traffic derivatives must
be rebuilt for modified tiles before using this as a playable world.
"""
import argparse,hashlib,json,math,shutil
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree

def load(p):return json.loads(p.read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,separators=(',',':')))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def footprint(rows,cat):
 r=np.asarray(rows,float);a=r[:,0].astype(int);w=np.asarray([cat[i]['width'] for i in a])/2+.25;d=np.asarray([cat[i]['depth'] for i in a])/2+.25;c=np.cos(r[:,6]);sn=np.sin(r[:,6]);u=w[:,None]*[-1,1,1,-1];v=d[:,None]*[-1,-1,1,1];return s.polygons(np.stack([r[:,3,None]+c[:,None]*u+sn[:,None]*v,r[:,5,None]-sn[:,None]*u+c[:,None]*v],-1))
def apply(base,delta,out):
 if out.exists():raise ValueError('Output directory must not exist')
 audit=load(delta/'manifest.json');base_m=load(base/'frontage/manifest.json');cat=load(base/'frontage/catalog.json');r=load(base/'traffic-roads.json');new=load(delta/'roads.json')['roads'];old_ids={q['id'] for q in r['roads']};ids={q['id'] for q in new};assert len(ids)==len(new)==audit['newRoads'] and not ids&old_ids
 for k,p in [('baseCatalogSha256',base/'frontage/catalog.json'),('baseRoadsSha256',base/'traffic-roads.json'),('baseFrontageSha256',base/'frontage/manifest.json')]:
  if audit.get(k)!=sha(p):raise ValueError('Base mismatch: '+k)
 assert audit['roadsSha256']==sha(delta/'roads.json')
 old_nodes={}
 for q in r['roads']:old_nodes[q['a']]=q['points'][0];old_nodes[q['b']]=q['points'][-1]
 new_nodes={};new_road_shapes=[];all_new=[];files={f['key']:f for f in base_m['files']};new_files={f['key']:f for f in audit['files']};assert len(new_files)==len(audit['files'])
 for q in new:
  pp=np.asarray(q['points']);assert np.isfinite(pp).all();assert (pp[:,1]>.3).all();assert not s.LineString(pp[:,[0,2]]).intersects(s.box(27000,-23000,36500,-19700));assert np.max(abs(np.diff(pp[:,1]))/np.linalg.norm(np.diff(pp[:,[0,2]],axis=0),axis=1))<=.102
  for k,p in [(q['a'],pp[0]),(q['b'],pp[-1])]:
   if k in old_nodes:assert np.max(abs(p-old_nodes[k]))<.001
   if k in new_nodes:assert np.max(abs(p-new_nodes[k]))<.001
   new_nodes[k]=p
  new_road_shapes.append(s.LineString(pp[:,[0,2]]).buffer(q['width']/2+q['sidewalk']+.05))
 for k,f in new_files.items():
  p=delta/f['file'];assert sha(p)==f['sha256'];rows=load(p);assert len(rows)==f['count'];assert all(len(q)==12 and q[1] in ids and 0<=q[0]<len(cat) and all(math.isfinite(v) for v in q) for q in rows);all_new.extend(rows)
 assert len(all_new)==audit['newBuildings'];new_footprints=footprint(all_new,cat);rt=STRtree(new_road_shapes);bt=STRtree(new_footprints);pair=bt.query(new_footprints,predicate='intersects');assert np.all(pair[0]==pair[1]);assert not len(rt.query(new_footprints,predicate='intersects')[0])
 out.mkdir();(out/'frontage').mkdir();shutil.copy2(base/'frontage/catalog.json',out/'frontage/catalog.json');outfiles=[]
 for k in sorted(set(files)|set(new_files)):
  f=files.get(k);n=new_files.get(k);rows=(load(base/'frontage'/f['file']) if f else [])+(load(delta/n['file']) if n else []);record=dict(f or n);record['count']=len(rows);record.pop('sha256',None);save(out/'frontage'/record['file'],rows);outfiles.append(record)
 base_m.update(files=outfiles,placements=sum(f['count'] for f in outfiles));save(out/'frontage/manifest.json',base_m);r['roads'].extend(new);r['report']=dict(r.get('report',{}),cityExpansionRoads=len(new),cityExpansionBuildings=len(all_new),roadSections=len(r['roads']));save(out/'traffic-roads.json',r)
 # Remove only trees whose original conservative crown bounds intersect added buildings/roads.
 removed=0;tm=base/'trees/placements/manifest.json'
 if tm.exists():
  t=load(tm);entries=[];forest=urban=0
  for f in t['files']:
   rows=load(tm.parent/f['file']);keep=[]
   for q in rows:
    pt=s.Point(q[1],q[3]).buffer(t['maxRadius']+.15)
    if len(rt.query(pt,predicate='intersects')) or len(bt.query(pt,predicate='intersects')):removed+=1;continue
    keep.append(q);forest+=q[-1]==1;urban+=q[-1]!=1
   if keep:
    p=out/'trees/placements'/f['file'];save(p,keep);entries.append(dict(f,count=len(keep),sha256=sha(p)))
  t.update(files=entries,trees=forest+urban,forest=forest,urban=urban,cityExpansionRemoved=removed);save(out/'trees/placements/manifest.json',t)
 report=dict(buildings=base_m['placements'],roads=len(r['roads']),newBuildings=len(all_new),newRoads=len(new),treesRemoved=removed,airportPreserved=True,pavingRebuildRequired=True,grassRebuildRequired=True);save(out/'city-expansion-audit.json',report);print(report)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('delta',type=Path);p.add_argument('out',type=Path);a=p.parse_args();apply(a.base,a.delta,a.out)

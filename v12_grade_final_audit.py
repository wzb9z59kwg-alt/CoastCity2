"""Audit the revised tiles in parallel; unchanged paint retains its previous audit."""
import argparse,collections,concurrent.futures,hashlib,json
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from v12_grade_integrated import parts,gradients,curb_pairs

def check(item):
 name,paving,markings,repair,*options=item;preserve=options[0] if options else True;o,old=parts(paving/name);n,new=parts(repair/'paving'/name);assert o==n and old.keys()==new.keys();pos=[];deltas=[];stats=collections.Counter();maxgrade=0.;maxraise=0.
 for k in old:
  t=old[k][1];q=new[k][1];assert t.shape==q.shape and np.array_equal(t[:,:,[0,2]],q[:,:,[0,2]]);delta=q[:,:,1]-t[:,:,1];assert delta.min()>=-1e-6;maxraise=max(maxraise,float(delta.max()));fixed=np.any((t[:,:,[0,2]]<=1e-5)|(t[:,:,[0,2]]>=512-1e-5),axis=2);assert not preserve or np.max(np.abs(delta[fixed]),initial=0)==0;pos.append(t[:,:,[0,2]].reshape(-1,2));deltas.append(delta.ravel());stats[k]+=len(t)
  if k=='Asphalt':
   a=np.linalg.norm(gradients(t)[1],axis=1);b=np.linalg.norm(gradients(q)[1],axis=1);maxgrade=float(b.max());assert maxgrade<.15;stats['removedOver15']+=int((a>.15).sum());stats['removedOver30']+=int((a>.3).sum())
  if k=='Gehweg':
   a=gradients(t)[1];b=gradients(q)[1];assert np.max(np.abs(b)-np.maximum(.15,np.abs(a)))<.003
 xy=np.concatenate(pos);dh=np.concatenate(deltas);vertices,ix=np.unique(xy,axis=0,return_inverse=True);mn=np.full(ix.max()+1,np.inf);mx=-mn.copy();np.minimum.at(mn,ix,dh);np.maximum.at(mx,ix,dh);shared=float(np.max(mx-mn));assert shared<.0002;faces=dict(zip(old.keys(),np.split(ix,np.cumsum([len(x) for x in pos])[:-1])));pairs=curb_pairs(vertices,faces);near=max((abs(mx[a]-mx[b]) for a,b in pairs),default=0.);assert near<.0002
 paintname=name.replace('paving-','marking-');paint=repair/'markings'/paintname;err=0.
 if (markings/paintname).exists():
  po,original=parts(markings/paintname);pn,revised=parts(paint);assert po==pn==o and original.keys()==revised.keys();src=new['Asphalt'][1];tree=STRtree(s.polygons(src[:,:,[0,2]]))
  for k,(_,t) in revised.items():
   prev=original[k][1];assert t.shape==prev.shape and np.array_equal(t[:,:,[0,2]],prev[:,:,[0,2]]);xz=t[:,:,[0,2]];j,i=tree.query(s.points(xz.mean(1)),predicate='intersects');p=src[i];normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);q=xz[j];y=p[:,0,1,None]-(normal[:,0,None]*(q[:,:,0]-p[:,0,0,None])+normal[:,2,None]*(q[:,:,1]-p[:,0,2,None]))/normal[:,1,None];error=np.max(np.abs(t[j,:,1]-y-.018),axis=1);best=np.full(len(t),np.inf);np.minimum.at(best,j,error);err=max(err,float(best.max()));assert err<.003;assert (np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1]>0).all();stats['paintTriangles']+=len(t)
 return dict(file=name,counts=dict(stats),maxGrade=maxgrade,maxRaise=maxraise,sharedDeltaError=shared,nearCurbDeltaError=near,paintError=err)

def main(paving,markings,repair,out,offset,limit,workers):
 rows=[r for p in sorted(repair.glob('report-*.json')) for r in json.loads(p.read_text())];names=sorted(r['file'] for r in rows if r['accepted']);assert len(names)==len(set(names));items=[(n,paving,markings,repair) for n in names[offset:offset+limit]]
 with concurrent.futures.ProcessPoolExecutor(workers) as pool:r=list(pool.map(check,items))
 out.mkdir(exist_ok=True,parents=True);(out/f'checked-{offset:04}.json').write_text(json.dumps(r,separators=(',',':')));print(dict(checked=len(r),maxGrade=max((q['maxGrade'] for q in r),default=0),paintError=max((q['paintError'] for q in r),default=0)),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('paving',type=Path);p.add_argument('markings',type=Path);p.add_argument('repair',type=Path);p.add_argument('out',type=Path);p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=250);p.add_argument('--workers',type=int,default=4);a=p.parse_args();main(a.paving,a.markings,a.repair,a.out,a.offset,a.limit,a.workers)

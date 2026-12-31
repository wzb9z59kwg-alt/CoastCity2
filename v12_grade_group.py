"""Experimental coupled multi-tile grade repair with interpolated seam constraints.
A group is either accepted in full or rejected. No source file is modified.
"""
import argparse,collections,concurrent.futures,json,math
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from scipy.optimize import linprog
from scipy.sparse import coo_matrix,vstack
from v12_grade_integrated import parts,gradients
from v12_source_geometry import write_glb
from v12_seam_audit import intervals,compare

SIZE=512

def groups_for(root,targets):
 m=json.loads((root/'manifest.json').read_text());at={tuple(x['origin'][::2]):x['file'] for x in m['files']};by={v:k for k,v in at.items()};groups=[]
 for name in sorted(targets):
  x,z=by[name];g={at[i,j] for i in [x-SIZE,x,x+SIZE] for j in [z-SIZE,z,z+SIZE] if (i,j) in at}
  while any(g&h for h in groups):
   h=next(h for h in groups if g&h);groups.remove(h);g|=h
  groups.append(g)
 return sorted([sorted(g) for g in groups],key=lambda g:(len(g),g[0]))

def paint_reproject(old,new,paint):
 po,pp=parts(paint);poly=s.polygons(old[:,:,[0,2]]);tree=STRtree(poly);out=[]
 for k,(color,t) in pp.items():
  xz=t[:,:,[0,2]];j,i=tree.query(s.points(xz.mean(1)),predicate='intersects');src=old[i];d=src[:,1:,:][:,:,[0,2]]-src[:,0,None,:][:,:,[0,2]];weights=np.einsum('tvi,tij->tvj',xz[j]-src[:,0,None,:][:,:,[0,2]],np.linalg.inv(d));w=np.concatenate([1-weights.sum(2,keepdims=True),weights],2);orig=np.einsum('tvi,ti->tv',w,src[:,:,1]);delta=np.einsum('tvi,ti->tv',w,new[i,:,1]-src[:,:,1]);error=np.max(np.abs(t[j,:,1]-orig-.018),axis=1);outside=s.distance(s.points(xz[j].reshape(-1,2)),np.repeat(poly[i],3)).reshape(-1,3).max(axis=1);good=(error<.003)&(outside<.00015);j=j[good];delta=delta[good];chosen,first=np.unique(j,return_index=True);assert len(chosen)==len(t),'paint face not found';q=t.copy();q[chosen,:,1]+=delta[first];q=q.astype('f4').astype(float);out.append((k,color,q))
 return po,out

def solve(root,paint,output,names):
 # Local variables instead of global snapping: every seam equality is linear interpolation.
 tiles={};origin_index={};cursor=0
 for name in names:
  o,ps=parts(root/name);keys=list(ps);counts=[len(ps[k][1])*3 for k in keys];flat=np.concatenate([ps[k][1].reshape(-1,3) for k in keys]);v,idx=np.unique(flat[:,[0,2]],axis=0,return_inverse=True);f=np.split(idx,np.cumsum(counts)[:-1]);faces={k:ff.reshape(-1,3)+cursor for k,ff in zip(keys,f)};bad='Bordstein' in ps and not set(faces['Bordstein'].ravel())<=set(faces['Asphalt'].ravel())&set(faces['Gehweg'].ravel());tiles[name]=dict(origin=o,parts=ps,xy=v,faces=faces,offset=cursor,byxy={tuple(p):i+cursor for i,p in enumerate(v)},seams=intervals(root/name,SIZE),fixed=bad);origin_index[o[0],o[2]]=name;cursor+=len(v)
 fixed=np.zeros(cursor,bool);blocks=[];rhs=[];eq_r=[];eq_c=[];eq_v=[];eqn=0
 for name,tile in tiles.items():
  o=tile['origin'];v=tile['xy'];idx=np.arange(len(v))+tile['offset'];
  if tile['fixed']:fixed[idx]=True
  for axis,step in [(0,(SIZE,0)),(1,(0,SIZE))]:
   for sign,bound in [(-1,0),(1,SIZE)]:
    neighbor=origin_index.get((o[0]+step[0]*sign,o[2]+step[1]*sign));side=(np.abs(v[:,axis]-bound)<1e-5)
    if neighbor is None:fixed[idx[side]]=True
  for k in ('Asphalt','Gehweg'):
   if k not in tile['parts']:continue
   t=tile['parts'][k][1];c,g=gradients(t);ids=tile['faces'][k];n=len(t);row=np.repeat(np.arange(n*2),3);col=np.repeat(ids,2,axis=0).ravel();A=coo_matrix((c.ravel(),(row,col)),shape=(n*2,cursor)).tocsr()
   if k=='Asphalt' and not tile['fixed']:
    for angle in np.arange(8)*np.pi/8:
     u,w=np.cos(angle),np.sin(angle);P=u*A[0::2]+w*A[1::2];pg=u*g[:,0]+w*g[:,1];cap=.1495*np.cos(np.pi/16);blocks.extend([P,-P]);rhs.extend([cap-pg,cap+pg])
   else:
    cap=np.maximum(.15,np.abs(g));blocks.extend([A,-A]);rhs.extend([(cap-g).ravel(),(cap+g).ravel()])
 # For both sides of each material seam, enforce equal interpolated deltas at every
 # overlap breakpoint. At unmatched stretches freeze the entire source edge segment.
 for name,t in tiles.items():
  ox,_,oz=t['origin']
  for axis,neighbor_origin in [(0,(ox+SIZE,oz)),(2,(ox,oz+SIZE))]:
   neighbor=origin_index.get(neighbor_origin)
   if neighbor is None:continue
   q=tiles[neighbor];ax=axis//2
   def id_at(tile,side,u):
    xy=[0.,0.];xy[ax]=SIZE if side else 0.;xy[1-ax]=u;return tile['byxy'][tuple(xy)]
   for material in ('Asphalt','Gehweg'):
    a=t['seams'].get((axis,1,material),[]);b=q['seams'].get((axis,0,material),[]);ca=np.zeros(len(a));cb=np.zeros(len(b));i=j=0
    while i<len(a) and j<len(b):
     p,r=a[i],b[j];lo=max(p[0],r[0]);hi=min(p[1],r[1]);
     if hi-lo>1e-6:
      ca[i]+=hi-lo;cb[j]+=hi-lo;ids=[id_at(t,1,p[0]),id_at(t,1,p[1]),id_at(q,0,r[0]),id_at(q,0,r[1])]
      for u in (lo,hi):
       f=(u-p[0])/(p[1]-p[0]);g=(u-r[0])/(r[1]-r[0]);eq_r.extend([eqn]*4);eq_c.extend(ids);eq_v.extend([1-f,f,g-1,-g]);eqn+=1
     if p[1]<=r[1]+1e-8:i+=1
     if r[1]<=p[1]+1e-8:j+=1
    for tile,side,edges,cover in [(t,1,a,ca),(q,0,b,cb)]:
     for e,length in zip(edges,cover):
      if length<e[1]-e[0]-1e-6:fixed[[id_at(tile,side,e[0]),id_at(tile,side,e[1])]]=True
 # No free boundary-only curb vertices outside checked paving/sidewalk seam coverage.
 involved=set(eq_c)
 for t in tiles.values():
  v=t['xy'];idx=np.arange(len(v))+t['offset'];outer=np.any((v<=1e-5)|(v>=SIZE-1e-5),axis=1)
  for i in idx[outer]:
   if i not in involved:fixed[i]=True
 eq=coo_matrix((eq_v,(eq_r,eq_c)),shape=(eqn,cursor)).tocsr();res=linprog(np.ones(cursor),A_ub=vstack(blocks),b_ub=np.concatenate(rhs),A_eq=eq,b_eq=np.zeros(eqn),bounds=[(0,0 if f else 2.) for f in fixed],method='highs',options={'time_limit':15})
 if not res.success:return dict(accepted=False,files=names,reason=res.message,variables=cursor,equalities=eqn)
 changed=[];data={};paintdata={};maxs=0.
 for name,tile in tiles.items():
  ps=tile['parts'];new={};raised=False
  for k,(c,t) in ps.items():
   y=t.copy();y[:,:,1]+=res.x[tile['faces'][k]];y=y.astype('f4').astype(float);raised|=bool(np.any(y[:,:,1]!=t[:,:,1]));assert np.min(y[:,:,1]-t[:,:,1])>=-1e-6;new[k]=(c,y)
   if k=='Asphalt' and not tile['fixed']:
    grade=float(np.linalg.norm(gradients(y)[1],axis=1).max());assert grade<.15;maxs=max(maxs,grade)
  if raised:
   changed.append(name);data[name]=(tile['origin'],[(k,*new[k]) for k in ps]);fn=name.replace('paving-','marking-');path=paint/fn
   if path.exists():paintdata[fn]=paint_reproject(ps['Asphalt'][1],new['Asphalt'][1],path)
 # Write only after the entire group has passed, then verify every shared seam.
 (output/'paving').mkdir(parents=True,exist_ok=True);(output/'markings').mkdir(parents=True,exist_ok=True)
 for name,(o,p) in data.items():write_glb(output/'paving'/name,p,o)
 for name,(o,p) in paintdata.items():write_glb(output/'markings'/name,p,o)
 revised={name:intervals(output/'paving'/name,SIZE) if name in data else t['seams'] for name,t in tiles.items()}
 for name,t in tiles.items():
  x,_,z=t['origin']
  for axis,co in [(0,(x+SIZE,z)),(2,(x,z+SIZE))]:
   q=origin_index.get(co)
   if q:
    for material in ('Asphalt','Gehweg'):
     n,w,bad,length=compare(revised[name].get((axis,1,material),[]),revised[q].get((axis,0,material),[]));assert w<.0001,(name,q,w)
 return dict(accepted=True,files=names,changed=changed,variables=cursor,equalities=eqn,maxGrade=maxs,maxRaise=float(res.x.max()))

def job(item):
 root,paint,out,names=item
 try:return solve(root,paint,out,names)
 except Exception as e:return dict(accepted=False,files=names,reason=str(e))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('paving',type=Path);p.add_argument('markings',type=Path);p.add_argument('report',type=Path);p.add_argument('out',type=Path);p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=1);p.add_argument('--workers',type=int,default=2);a=p.parse_args();targets=[x['file'] for x in json.loads(a.report.read_text()) if not x['accepted'] and x['reason']=='joint grade constraints infeasible'];groups=groups_for(a.paving,targets);a.out.mkdir(parents=True,exist_ok=True);items=[(a.paving,a.markings,a.out/f'group-{i:03}',g) for i,g in enumerate(groups) if a.offset<=i<a.offset+a.limit]
 with concurrent.futures.ProcessPoolExecutor(a.workers) as pool:r=list(pool.map(job,items))
 (a.out/f'report-{a.offset:03}.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2),flush=True)

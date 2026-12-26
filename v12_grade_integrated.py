"""Non-lowering pavement repair: one shared height delta per horizontal vertex.
Preserve tile boundary, curb height, original geometry and paint alignment.
Outputs are staged, never overwrite original tiles.
"""
import argparse,json,sys,concurrent.futures,os
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from scipy.optimize import linprog
from scipy.sparse import coo_matrix,vstack
from scipy.spatial import cKDTree
from v12_source_geometry import glb,write_glb

def parts(path):
 d,b=glb(path);out={}
 for p in d['meshes'][0]['primitives']:
  a=d['accessors'][p['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']];m=d['materials'][p['material']]
  out[m['name']]=(m['pbrMetallicRoughness']['baseColorFactor'][:3],np.frombuffer(b,dtype='<f4',count=a['count']*3,offset=v.get('byteOffset',0)).reshape(-1,3,3).astype(float))
 return d['nodes'][0]['translation'],out

def gradients(t):
 d=t[:,1:,:][:,:,[0,2]]-t[:,0,None,:][:,:,[0,2]];m=np.linalg.inv(d);c=np.concatenate([-m.sum(axis=2)[:,:,None],m],axis=2);g=np.einsum('tij,tj->ti',c,t[:,:,1]);return c,g

def curb_pairs(xy,faces,offset=0,tolerance=.001):
 """Keep submillimetre source discrepancies; bind their vertical displacements."""
 if 'Bordstein' not in faces:return []
 curb=np.unique(faces['Bordstein']);pairs=[]
 for name in ('Asphalt','Gehweg'):
  vertices=np.unique(faces[name]);missing=np.setdiff1d(curb,vertices)
  if len(missing):
   distance,nearest=cKDTree(xy[vertices-offset]).query(xy[missing-offset]);assert distance.max()<=tolerance,'Nonconforming curb vertices exceed 1 mm';pairs.extend(zip(missing.tolist(),vertices[nearest].tolist()))
 return pairs

def repair(source,paint,out,limit=.1,radial=False):
 o,ps=parts(source);names=list(ps);counts=[len(ps[k][1])*3 for k in names];flat=np.concatenate([ps[k][1].reshape(-1,3) for k in names]);v,idx=np.unique(flat[:,[0,2]],axis=0,return_inverse=True);f=np.split(idx,np.cumsum(counts)[:-1]);faces={k:ff.reshape(-1,3) for k,ff in zip(names,f)}
 pairs=curb_pairs(v,faces)
 eq=coo_matrix((np.tile([1.,-1.],len(pairs)),(np.repeat(np.arange(len(pairs)),2),np.asarray(pairs,dtype=int).ravel())),shape=(len(pairs),len(v))).tocsr()
 blocks=[];rhs=[];stats={}
 for k in ('Asphalt','Gehweg'):
  if k not in ps:continue
  t=ps[k][1];c,g=gradients(t);ids=faces[k];n=len(t);row=np.repeat(np.arange(n*2),3);col=np.repeat(ids,2,axis=0).ravel();A=coo_matrix((c.ravel(),(row,col)),shape=(n*2,len(v))).tocsr();stats[k]=float(np.linalg.norm(g,axis=1).max())
  if k=='Asphalt' and radial:
   for angle in np.arange(8)*np.pi/8:
    u,w=np.cos(angle),np.sin(angle);P=u*A[0::2]+w*A[1::2];pg=u*g[:,0]+w*g[:,1];cap=.1495*np.cos(np.pi/16);blocks.extend([P,-P]);rhs.extend([cap-pg,cap+pg])
  else:
   blocks.extend([A,-A]);cap=np.full_like(g,limit) if k=='Asphalt' else np.maximum(.15,np.abs(g));rhs.extend([(cap-g).ravel(),(cap+g).ravel()])
 fixed=np.any((v<=1e-5)|(v>=512-1e-5),axis=1);res=linprog(np.ones(len(v)),A_ub=vstack(blocks),b_ub=np.concatenate(rhs),A_eq=eq,b_eq=np.zeros(len(pairs)),bounds=[(0,0 if fix else 2.) for fix in fixed],method='highs')
 if not res.success:return {'file':source.name,'accepted':False,'reason':'joint grade constraints infeasible'}
 new={}
 for k in names:
  col,t=ps[k];q=t.copy();q[:,:,1]+=res.x[faces[k]];q=q.astype('f4').astype(float);assert np.min(q[:,:,1]-t[:,:,1])>=-1e-6;assert np.max(np.abs(q[:,:,1][fixed[faces[k]]]-t[:,:,1][fixed[faces[k]]]),initial=0)==0;new[k]=(col,q)
 old=ps['Asphalt'][1];corrected=new['Asphalt'][1];_,g=gradients(corrected);maxs=float(np.linalg.norm(g,axis=1).max());assert maxs<.15,maxs
 # Reproject existing paint to corresponding corrected triangles. All paint is already clipped
 # to source faces. Pick the containing source plane via centroid, validate all vertices.
 paint_parts=[];err=0.;num=0
 if paint.exists():
  po,pp=parts(paint);assert po==o;poly=s.polygons(old[:,:,[0,2]]);tree=STRtree(poly)
  for k,(color,t) in pp.items():
   xz=t[:,:,[0,2]];pairs=tree.query(s.points(xz.mean(1)),predicate='intersects');j,i=pairs;src=old[i];d=src[:,1:,:][:,:,[0,2]]-src[:,0,None,:][:,:,[0,2]];weights=np.einsum('tvi,tij->tvj',xz[j]-src[:,0,None,:][:,:,[0,2]],np.linalg.inv(d));w=np.concatenate([1-weights.sum(2,keepdims=True),weights],2);orig=np.einsum('tvi,ti->tv',w,src[:,:,1]);delta=np.einsum('tvi,ti->tv',w,corrected[i,:,1]-src[:,:,1]);error=np.max(np.abs(t[j,:,1]-orig-.018),axis=1);outside=s.distance(s.points(xz[j].reshape(-1,2)),np.repeat(poly[i],3)).reshape(-1,3).max(axis=1);good=(error<.003)&(outside<.00015);j=j[good];delta=delta[good];chosen,first=np.unique(j,return_index=True);assert len(chosen)==len(t),'paint face not found';q=t.copy();q[chosen,:,1]+=delta[first];q=q.astype('f4').astype(float);err=max(err,float(np.max(np.abs(q[chosen,:,1]-t[chosen,:,1]-delta[first]))));num+=len(q);paint_parts.append((k,color,q))
 (out/'paving').mkdir(parents=True,exist_ok=True);write_glb(out/'paving'/source.name,[(k,*new[k]) for k in names],o)
 if paint_parts:
  (out/'markings').mkdir(parents=True,exist_ok=True);write_glb(out/'markings'/paint.name,paint_parts,o)
 return dict(file=source.name,accepted=True,maxBefore=stats['Asphalt'],maxAfter=maxs,maxRaise=float(res.x.max()),paintTriangles=num,paintRoundoff=err,sidewalkMaxBefore=stats.get('Gehweg'),sidewalkMaxAfter=float(np.linalg.norm(gradients(new['Gehweg'][1])[1],axis=1).max()) if 'Gehweg' in new else None)

def job(args):
 p,m,o,limit,radial=args
 try:return repair(p,m,o,limit,radial)
 except Exception as e:return dict(file=p.name,accepted=False,reason=str(e))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('paving',type=Path);p.add_argument('markings',type=Path);p.add_argument('affected',type=Path);p.add_argument('out',type=Path);p.add_argument('--limit',type=int,default=903);p.add_argument('--offset',type=int,default=0);p.add_argument('--grade',type=float,default=.1);p.add_argument('--radial',action='store_true');p.add_argument('--workers',type=int,default=2);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=sorted(json.loads(a.affected.read_text()),key=lambda x:-x['max'])[a.offset:a.offset+a.limit];jobs=[(a.paving/r['file'],a.markings/r['file'].replace('paving-','marking-'),a.out,a.grade,a.radial) for r in rows]
 with concurrent.futures.ProcessPoolExecutor(a.workers) as pool:r=list(pool.map(job,jobs))
 (a.out/f'report-{a.offset:04}.json').write_text(json.dumps(r,indent=2));good=[q for q in r if q['accepted']];print(dict(attempted=len(r),accepted=len(good),maxAfter=max((q['maxAfter'] for q in good),default=0),paintTriangles=sum(q['paintTriangles'] for q in good),failures=[q for q in r if not q['accepted']][:5]),flush=True)

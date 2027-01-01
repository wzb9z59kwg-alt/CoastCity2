"""Actual-source wheel skin QA. Run from repository root with an isolated account DB.
This checks vertex clearance and sampled triangle interior residual, not fully articulated fingers.
The ordinary driver's existing source skeleton and animation are preserved.
"""
import server
import subprocess, json, gzip,struct,numpy as np
from pathlib import Path
src=Path('test_wc_cabin_motion.cjs').read_text().replace('let maxErr=0,maxLen','let metrics=[];let maxErr=0,maxLen')
src=src.replace('if(driver){const e=',"if(driver&&pitch===0&&roll===0){metrics.push({id,key,steer,scale:Array.from(scale),mat:Array.from(mat),wheel:state.cabinWheel});}if(driver){const e=")
src=src.replace('shoeMin,feetBad,examples','shoeMin,feetBad,metrics,examples')
p=subprocess.run(['node','-e',src],input=server.HTML,capture_output=True,check=True)
frames=json.loads(p.stdout)['metrics'];print('Pose samples',len(frames),flush=True)
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
def rx(p,a):
 c,s=np.cos(a),np.sin(a);return np.c_[p[:,0],p[:,1]*c-p[:,2]*s,p[:,1]*s+p[:,2]*c]
def mesh(name):
 p=Path('human-v3/'+name+'.whv.gz');b=gzip.decompress(p.read_bytes() if p.exists() else b''.join(Path(str(p)+'.part'+str(i).zfill(2)).read_bytes() for i in range(8)));n=struct.unpack_from('<I',b,4)[0]; h=json.loads(b[8:8+n]);data=b[8+n:];out=[]
 for part in h['parts']:
  x=np.frombuffer(data[part['offset']:part['offset']+part['vertices']*32],dtype='u1').reshape(-1,32);p=x[:,:12].copy().view('<f4');j=x[:,22:26];w=x[:,26:30].astype(float)/255.;w=w/np.maximum(w.sum(1,keepdims=True),1e-8);hw=np.sum(w*((j==8)|(j==14)),axis=1);ix=np.frombuffer(data[part['indexOffset']:part['indexOffset']+part['indices']*2],dtype='<u2').reshape(-1,3)
  valid=hw>.001
  if not valid.any():continue
  # Only geometry attached to hands, including triangles bridging mixed skin weights.
  face=ix[valid[ix].any(axis=1)]
  sign=np.sign(p[:,0]); palm=np.c_[sign*.5115,np.full(len(p),.99985),np.full(len(p),.27425)]
  axis=unit(np.c_[sign*.04,np.full(len(p),-.079),np.full(len(p),.096)]); inward=unit(np.c_[-sign*.89,np.full(len(p),-.40),np.zeros(len(p))]);reach=np.maximum(0,np.sum((p-palm)*axis,axis=1)-.012);angle=1.35*np.clip(reach/.067,0,1);curved=np.where(angle>.001,reach*np.sin(angle)/np.maximum(angle,.001),reach);fold=np.where(angle>.001,reach*(1-np.cos(angle))/np.maximum(angle,.001),0)
  rp=p+hw[:,None]*(axis*(curved-reach)[:,None]+inward*fold[:,None]);out.append((rp,j,w,valid,face))
 return out
cache={};stats={'vertexN':0,'beforeInside':0,'afterInside':0,'triangleN':0,'triangleBeforeInside':0,'triangleAfterInside':0,'minVertex':1,'minTriangle':1,'maxPush':0}
for frame in frames:
 name=frame['id'];parts=cache.setdefault(name,mesh(name)) if name not in cache else cache[name]
 bone=np.asarray(frame['mat']).reshape(18,4,4).transpose(0,2,1);wheel=frame['wheel'];C=np.asarray(wheel['center']);R=wheel['major'];t=wheel['tube'];tilt=wheel['tilt']
 for rp,j,w,valid,face in parts:
  sk=np.einsum('nk,nkij,nj->ni',w,bone[j],np.c_[rp,np.ones(len(rp))])[:,:3]*np.asarray(frame['scale'])
  z=rx(sk-C,-tilt);rad=np.linalg.norm(z[:,:2],axis=1);d=np.sqrt((rad-R)**2+z[:,2]**2)
  affected=valid&(rad>.0001)&(d<t+.003);stats['vertexN']+=int(valid.sum());stats['beforeInside']+=int((valid&(d<t)).sum())
  tr0=z[face];p0=np.concatenate([tr0.mean(1),(tr0[:,0]+tr0[:,1])*.5,(tr0[:,1]+tr0[:,2])*.5,(tr0[:,2]+tr0[:,0])*.5]);dt0=np.sqrt((np.linalg.norm(p0[:,:2],axis=1)-R)**2+p0[:,2]**2)-t;stats['triangleBeforeInside']+=int((dt0<-.00001).sum());dr=np.c_[rad-R,z[:,2]];norm=dr/np.maximum(d[:,None],1e-9);norm[d<1e-5]=[1,0];v=norm*(t+.003);rr=z[:,:2]/np.maximum(rad[:,None],1e-9);new=np.c_[rr*(R+v[:,0])[:,None],v[:,1]];z[affected]=new[affected]
  d2=np.sqrt((np.linalg.norm(z[:,:2],axis=1)-R)**2+z[:,2]**2);stats['afterInside']+=int((valid&(d2<t-1e-7)).sum());stats['minVertex']=min(stats['minVertex'],float((d2[valid]-t).min()));stats['maxPush']=max(stats['maxPush'],float((t+.003-d[affected]).max()) if affected.any() else 0)
  tr=z[face]
  # Test actual triangle centroids and all edge midpoints; no claim exact continuous surface collision.
  pts=np.concatenate([tr.mean(1),(tr[:,0]+tr[:,1])*.5,(tr[:,1]+tr[:,2])*.5,(tr[:,2]+tr[:,0])*.5]);dt=np.sqrt((np.linalg.norm(pts[:,:2],axis=1)-R)**2+pts[:,2]**2)-t;stats['triangleN']+=len(dt);stats['triangleAfterInside']+=int((dt<-.00001).sum());stats['minTriangle']=min(stats['minTriangle'],float(dt.min()))
print(stats,flush=True)

assert stats['vertexN']>10000 and stats['beforeInside']>0
assert stats['afterInside']==0 and stats['minVertex']>=.0029
assert stats['triangleAfterInside']<stats['triangleBeforeInside']*.10
assert stats['maxPush']<.022

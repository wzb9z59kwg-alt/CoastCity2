"""Actual source-certified ordinary driver shoe/footwell regression.
Run from the repository root with an isolated account DB.
Each actual source pose is checked against source UV and cabin triangle ray
surfaces. Sampled hand/whole body visual clearance is not asserted here.
No new geometry, game controls, passenger positions or real driving physics.
"""
import server
import subprocess,json,gzip,struct,re,numpy as np
from pathlib import Path
src=Path('test_wc_author_cabin_motion.cjs').read_text()
src=src.replace("['milo','niko','claude','ref-f17','ref-m19']","['milo','niko','claude',...new Set(Array.from({length:102},(_,i)=>R.referenceModelId('npc-'+String(i).padStart(3,'0')))),'ref-p00','ref-p01','ref-p02']")
src=src.replace('for(const key of cx.keys)for(let i=0;i<([\\\'sport\\\',\\\'hyper\\\'].includes(key)?2:4);i++)','for(const key of cx.keys)for(let i=0;i<1;i++)').replace('for(const steer of [-.5,0,.5])for(const [pitch,roll] of [[0,0],[.4,.8],[-1.2,2.4],[.2,Math.PI]])','for(const steer of [0])for(const [pitch,roll] of [[0,0]])')
src=src.replace('let maxErr=0,maxLen','let metrics=[];let maxErr=0,maxLen')
src=src.replace('if(driver){const e=',"if(driver&&Number.isFinite(state.cabinFloor)&&pitch===0&&roll===0&&steer===0){metrics.push({id,key,f,scale:Array.from(scale),mat:Array.from(mat),floor:f.y+state.cabinFloor*f.size[1]*m.scale});}if(driver){const e=")
src=src.replace('shoeMin,feetBad,examples','shoeMin,feetBad,metrics,examples')
src=src.replace("for(let i=0;i<(cx.sourcefit(key).seatCount);i++)","for(let i=0;i<1;i++)").replace('&&maxErr<.015','')
p=subprocess.run(['node','-e',src],input=server.HTML,capture_output=True)
if p.returncode:print('Source pose diagnostic',p.returncode,p.stderr[-1000:].decode(),flush=True)
assert p.returncode==0 and p.stdout
frames=json.loads(p.stdout)['metrics'];print('Pose samples',len(frames),flush=True)
registry=json.loads(Path('wc_author_car_registry.json').read_text());rows=[dict(key=k,triangles=v['lods']['near']['triangles']) for k,v in registry.items()]
fit={k:v['fit'] for k,v in registry.items()}
DT=np.dtype([('pos','<i2',(3,)),('normal','i1',(3,)),('uv','<u2',(2,)),('tag','<u2')]);CDT=np.dtype([('pos','<i2',(3,)),('normal','i1',(3,)),('color','u1',(3,)),('tag','<u2')])
def grid(key):
 r=next(x for x in rows if x['key']==key);raw=gzip.decompress(Path('wc_newcar_'+key+'_uv_near.bin.gz').read_bytes());v=np.frombuffer(raw[:r['triangles']*45],DT);c=np.frombuffer(raw[r['triangles']*45:],CDT);tri=np.concatenate([v['pos'],c['pos']]).astype(float).reshape(-1,3,3)*.001;b=fit[key]['body'];tri[:,:,0]=tri[:,:,0]*b[0]+b[2];tri[:,:,1]*=b[1]
 tri=tri[(tri[:,:,0].max(1)>.05)&(tri[:,:,0].min(1)<.7)&(tri[:,:,2].max(1)>-.40)&(tri[:,:,2].min(1)<1.55)]
 a=tri[:,0];e1=tri[:,1]-a;e2=tri[:,2]-a;det=e1[:,0]*e2[:,2]-e1[:,2]*e2[:,0];valid=np.abs(det)>1e-10
 tri=tri[valid];a=a[valid];e1=e1[valid];e2=e2[valid];det=det[valid];bin={}
 for i,(l,h) in enumerate(zip(tri.min(1),tri.max(1))):
  for xx in range(max(0,int(np.floor(l[0]/.025))),min(28,int(np.floor(h[0]/.025)))+1):
   for zz in range(max(-16,int(np.floor(l[2]/.025))),min(62,int(np.floor(h[2]/.025)))+1):bin.setdefault((xx,zz),[]).append(i)
 return a,e1,e2,det, {k:np.asarray(v,dtype=int) for k,v in bin.items()}
def hits(g,x,z):
 a,e1,e2,det,bin=g;i=bin.get((int(np.floor(x/.025)),int(np.floor(z/.025))))
 if i is None:return []
 a=a[i];e1=e1[i];e2=e2[i];d=det[i];qx=x-a[:,0];qz=z-a[:,2];u=(qx*e2[:,2]-qz*e2[:,0])/d;v=(e1[:,0]*qz-e1[:,2]*qx)/d
 ok=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
 return np.unique(np.round((a[:,1]+u*e1[:,1]+v*e2[:,1])[ok],4))
def mesh(name):
 p=Path('human-v3/'+name+'.whv.gz');b=gzip.decompress(p.read_bytes() if p.exists() else b''.join(Path(str(p)+'.part'+str(i).zfill(2)).read_bytes() for i in range(8)));n=struct.unpack_from('<I',b,4)[0]; h=json.loads(b[8:8+n]);data=b[8+n:];out=[]
 for part in h['parts']:
  x=np.frombuffer(data[part['offset']:part['offset']+part['vertices']*32],dtype='u1').reshape(-1,32);p=x[:,:12].copy().view('<f4');j=x[:,22:26];w=x[:,26:30].astype(float)/255.;w=w/np.maximum(w.sum(1,keepdims=True),1e-8);foot=(w*((j==11)|(j==17))).sum(1)>.65
  if foot.any():out.append((p[foot],j[foot],w[foot]))
 return out
meshes={};grids={};results=[]
for frame in frames:
 name=frame['id'];key=frame['key'];parts=meshes.setdefault(name,mesh(name)) if name not in meshes else meshes[name];g=grids.setdefault(key,grid(key)) if key not in grids else grids[key]
 bone=np.asarray(frame['mat']).reshape(18,4,4).transpose(0,2,1);f=frame['f'];scale=np.asarray(frame['scale']);P=[]
 for p,j,w in parts:P.append(np.einsum('nk,nkij,nj->ni',w,bone[j],np.c_[p,np.ones(len(p))])[:,:3]*scale+np.asarray([f['x'],f['y'],f['z']]))
 pts=np.vstack(P);pts=pts[np.unique(np.round(pts/.004),axis=0,return_index=True)[1]];low,high=pts.min(0),pts.max(0);bad=0;badfloor=0;outside=0;minhead=5;maxgap=0;examples=[]
 for x,y,z in pts:
  hh=hits(g,x,z)
  if len(hh)<2:outside+=1;continue
  # The topmost shell/floor layer below the certified driver sole bound.
  floorHits=hh[hh<=frame['floor']+.006];over=hh[hh>frame['floor']+.006]
  if not len(floorHits):outside+=1;continue
  floor=floorHits.max()
  if y<floor-.003:badfloor+=1
  if len(over):head=over.min();minhead=min(minhead,head-y)
  else:head=5
  if y>head+.006:bad+=1
  if bad and len(examples)<3 and y>head+.006:examples.append([round(x,3),round(y,3),round(z,3),round(head,3)])
 results.append({'id':name,'key':key,'points':len(pts),'lo':np.round(low,3).tolist(),'hi':np.round(high,3).tolist(),'targetFloor':round(frame['floor'],3),'badDash':bad,'badFloor':badfloor,'rayMissing':outside,'minHead':round(minhead,3),'example':examples})
print('Actual source driver poses',len(results),'shoe samples',sum(x['points'] for x in results),'bad dashboard',sum(x['badDash'] for x in results),'bad floor',sum(x['badFloor'] for x in results),'missing rays',sum(x['rayMissing'] for x in results),'minimum above shoe clearance',min(x['minHead'] for x in results),'bad examples',json.dumps([x for x in results if x['badDash'] or x['badFloor'] or x['rayMissing']]),flush=True)

assert {r['key'] for r in results}==set(registry)
assert len(results)==35*len(registry),len(results)
assert all(r['badDash']==0 and r['badFloor']==0 and r['rayMissing']==0 and r['minHead']>=0 for r in results),[r for r in results if r['badDash'] or r['badFloor'] or r['rayMissing'] or r['minHead']<0]

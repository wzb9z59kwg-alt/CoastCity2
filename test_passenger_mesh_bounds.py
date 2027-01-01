"""CPU bounds of actual skinned original source meshes at every captured passenger frame.
Generate actual runtime matrices: WC_SAMPLE_OUT=../passenger_samples node test_captured_passenger.cjs
Then: python test_passenger_mesh_bounds.py ../passenger_samples
No synthesized cabin geometry; use exact existing source cabin fit metadata and eight car classes.
"""
import sys, gzip,struct,json,re,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).parent;DIR=ROOT/'human-v3'
base=Path(sys.argv[1] if len(sys.argv)>1 else '../passenger_samples');records=json.loads(base.with_suffix('.json').read_text());raw=np.memmap(base.with_suffix('.bin'),mode='r',dtype='<f4')
source=(ROOT/'wc_traffic_occupants.js').read_text();bounds=json.loads(re.search(r'const wcCabinHumanBounds=(\{.*?\});',source,re.S).group(1));original_anchor_fields={k:[v[0],v[1][:2]+v[1][3:]] for k,v in sorted(bounds.items())};assert hashlib.sha256(json.dumps(original_anchor_fields,separators=(',',':'),sort_keys=True).encode()).hexdigest()=='4f7f40fe6e5fdb710fd64848b11c0155f13d34a7c9a174478d8f2f90899b99ce','driver and passenger seat height/roof/foot anchors unchanged';bounds.update(json.loads((ROOT/'geo_lead_bounds.json').read_text()));config=json.loads(re.sub(r'(?<![0-9])\.(?=[0-9])','0.',re.sub(r'(\w+):',r'"\1":',re.search(r'const wcTrafficCabins=(\{.*?\});',source,re.S).group(1))))
assert len(config)==8

def unpack(path):
 return gzip.decompress(path.read_bytes() if path.exists() else b''.join(path.with_name(path.name+f'.part{i:02d}').read_bytes() for i in range(8)))
pack={}
for group in ['ref-lod','ref-police-lod']:
 src=unpack(DIR/(group+'.whv.gz'));magic,n=struct.unpack_from('<4sI',src);assert magic==b'WCLD';m=json.loads(src[8:8+n]);pack[group]=(src,8+n,m['models'])
dtype=np.dtype([('pos','<f4',(3,)),('normal','<i2',(3,)),('uv','<u2',(2,)),('j','u1',(4,)),('w','u1',(4,)),('pad','u1',(2,))]);assert dtype.itemsize==32

def mesh(name,lod):
 if lod:
  src,start,models=pack['ref-police-lod' if name.startswith('ref-p') else 'ref-lod'];off,n=models[name];r=src[start+off:start+off+n]
 else:r=unpack(DIR/(name+'.whv.gz'))
 magic,n=struct.unpack_from('<4sI',r);assert magic==b'WHV3';m=json.loads(r[8:8+n]);b=memoryview(r)[8+n:];return m,np.concatenate([np.frombuffer(b,dtype=dtype,count=p['vertices'],offset=p['offset']) for p in m['parts']])

def skin(mats,v):
 p=np.concatenate([v['pos'],np.ones((len(v),1),np.float32)],axis=1);j=v['j'];w=v['w'].astype('float32');w/=np.maximum(.001,w.sum(1,keepdims=True));out=np.zeros((len(mats),len(v),3),np.float32)
 for k in range(4):
  M=mats[:,j[:,k],:3,:];out+=(M@p[None,:,:,None]).squeeze(-1)*w[None,:,k,None]
 return out
fails=[];fits=0;mesh_count=0;pose_count=0;min_roof=99;min_side=99;max_roof_exp=0;max_fore_exp=0;max_lateral_exp=0;max_head_move=0
for rec in records:
 id=rec['id'];lod=rec['lod'];meta,v=mesh(id,lod);scale=rec['scale'];offset=rec['offset']//4;mats=raw[offset:offset+rec['count']*288].reshape(-1,18,4,4).transpose(0,1,3,2);baseM=mats[:1];changed=np.max(np.abs(mats-baseM),axis=(0,2,3))>1.e-5;head=np.any(changed[v['j']]&(v['w']>0),axis=1);assert np.any(head) and np.any(~head)
 assert np.allclose(mats[:,~changed],baseM[:,~changed],atol=1e-5);stable=skin(baseM,v[~head])[0]*scale;oldhead=skin(baseM,v[head])[0]*scale;old=np.concatenate([stable,oldhead]);oldMin=old.min(0);oldMax=old.max(0)
 lo=oldMin.copy();hi=oldMax.copy();headlo=oldhead.min(0);headhi=oldhead.max(0);headmove=0
 for j in range(1,len(mats),4):
  q=skin(mats[j:j+4],v[head])*scale;lo=np.minimum(lo,q.min((0,1)));hi=np.maximum(hi,q.max((0,1)));headlo=np.minimum(headlo,q.min((0,1)));headhi=np.maximum(headhi,q.max((0,1)));headmove=max(headmove,float(np.linalg.norm(q-oldhead[None],axis=-1).max()))
 max_head_move=max(max_head_move,headmove);mesh_count+=1;pose_count+=len(mats)-1
 b=bounds[id][1];roof_exp=hi[1]-oldMax[1];fore_exp=max(oldMin[2]-lo[2],hi[2]-oldMax[2]);lat_exp=max(oldMin[0]-lo[0],hi[0]-oldMax[0]);max_roof_exp=max(max_roof_exp,roof_exp);max_fore_exp=max(max_fore_exp,fore_exp);max_lateral_exp=max(max_lateral_exp,lat_exp)
 roofmin=99;sidemin=99
 for key,q in config.items():
  for i in range(1,2 if key in ['sport','hyper'] else 4):
   rear=i>=2;pad=q[4 if rear else 3];ceil=q[6 if rear else 5];sx=min(q[7],q[8]/max(.18,b[2]));sy=min(q[7]+(.10 if key in ['suv','van'] else 0),(ceil-pad-.028)/max(.35,b[1]-b[0]));y=pad-b[0]*sy
   # Compare exact source mesh with existing fit, allowing only pre-existing rounded-table sub-mm tolerances.
   roof=ceil-(y+hi[1]*sy);side=q[8]-max(abs(lo[0]),abs(hi[0]))*sx;roofmin=min(roofmin,roof);sidemin=min(sidemin,side);min_roof=min(min_roof,roof);min_side=min(min_side,side);fits+=1
   # Cabin longitudinal boundaries are not explicitly provided in fit table. New head bounds may expand only <=2cm in fitted local Z; body and footwell are exact old pose.
   if roof<.002 or side<-.0015 or fore_exp*sx>.025:fails.append((id,lod,key,i,float(roof),float(side),float(fore_exp*sx)))
 print(id,'far' if lod else 'near','vertices',len(v),'head vertex displacement',round(headmove,4),'roof clearance',round(roofmin,4),'lateral clearance',round(sidemin,4),'longitudinal expansion',round(fore_exp,4),'old width',round(float(max(abs(oldMin[0]),abs(oldMax[0]))),4),'head width',round(float(max(abs(headlo[0]),abs(headhi[0]))),4),'table width',b[2],'changed',np.flatnonzero(changed).tolist(),flush=True)
print('RESULT',mesh_count,'actual source meshes',pose_count,'captured frames',fits,'valid vehicle passenger row fits','min roof',min_roof,'min lateral',min_side,'max roof expansion',max_roof_exp,'max fore expansion',max_fore_exp,'max lateral expansion',max_lateral_exp,'head vertex motion',max_head_move,'failures',json.dumps(fails));assert not fails

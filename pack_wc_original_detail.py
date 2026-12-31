"""Pack exact original GLB model geometry with its source RGB and material tags.
Each record: 3 x int16 xyz (centimetres), 3 x sRGB uint8, 1 x material tag.
No model geometry replacement or synthetic texture image. Supports source
parts exported as separate nodes. Usage: python pack_wc_original_detail.py FILE.glb
"""
import sys, pathlib, json, gzip, struct, re, hashlib, math, collections
import numpy as np
ROOT=pathlib.Path(__file__).parent
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
N={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def matrix(n):
 if 'matrix' in n:return np.array(n['matrix']).reshape(4,4).T
 x,y,z,w=n.get('rotation',[0,0,0,1]);m=np.eye(4);m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*np.array(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);return m
def pack(path):
 blob=path.read_bytes();magic,version,total,length,kind=struct.unpack_from('<4sIIII',blob);assert magic==b'glTF' and version==2 and length>0;g=json.loads(blob[20:20+length]);start=20+length+8
 j=json.load(gzip.open(ROOT/'wc_world_v14.json.gz'));f=json.load(gzip.open(ROOT/'wc_world_frontages.json.gz'));ids=sorted(set(r[0] for r in j['rows']+f['rows']));by={n.get('name'):i for i,n in enumerate(g['nodes'])}
 def access(index):
  a=g['accessors'][index];v=g['bufferViews'][a['bufferView']];dt=np.dtype(DT[a['componentType']]);n=N[a['type']];off=start+v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',dt.itemsize*n)
  d=np.ndarray((a['count'],n),dtype=dt,buffer=blob,offset=off,strides=(stride,dt.itemsize))
  if a.get('normalized') and dt.kind in 'ui':d=d.astype(np.float32)/np.iinfo(dt).max
  return d
 def visit(i,parent):
  n=g['nodes'][i];m=parent@matrix(n)
  if 'mesh'in n:
   for p in g['meshes'][n['mesh']]['primitives']:
    if p.get('mode',4)!=4:continue
    a=access(p['attributes']['POSITION']).astype(np.float32);a=a@m[:3,:3].T+m[:3,3];ix=access(p['indices']).ravel() if 'indices'in p else np.arange(len(a));ix=ix.reshape(-1,3)
    mat=g['materials'][p['material']] if 'material'in p else {};factor=np.array(mat.get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1]))[:3];co=access(p['attributes']['COLOR_0'])[:,:3] if 'COLOR_0'in p['attributes'] else np.ones((len(a),3))
    if co.dtype.kind in 'ui':co=co.astype(np.float32)/np.iinfo(co.dtype).max
    c=np.clip((co[ix].mean(axis=1))*factor,0,1);c=np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055);tag=mat.get('name','').lower()
    yield a[ix],c,tag,mat
  for child in n.get('children',[]):yield from visit(child,m)
 records=[];report={};missing=[];count=0
 for i in ids:
  name,kind,w,h,d,_=j['meta'][i]
  roots=[by[name]] if name in by else [k for k,n in enumerate(g['nodes']) if re.fullmatch(re.escape(name)+r'_(?:Teil_|part_)?\d+',n.get('name',''))]
  if not roots:missing.append([i,name]);continue
  batches=sum([list(visit(k,np.eye(4))) for k in roots],[])
  if not batches:missing.append([i,name]);continue
  bounds=np.concatenate([x[0].reshape(-1,3) for x in batches]);lo=bounds.min(0);hi=bounds.max(0);span=hi-lo
  if np.any(span<=0):raise ValueError(name)
  target=np.array([w,h,d]);origin=(lo+hi)/2;origin[1]=lo[1];scale=target/span
  # Only source mesh vertices are transformed into the existing map footprint.
  buf=[];cats=collections.Counter();tris=0
  for pts,c,label,mat in batches:
   pts=(pts-origin)*scale;pt=np.rint(pts*100);assert np.max(np.abs(pt))<32767,(i,name,pt.min(),pt.max())
   # Remove only degenerate triangles (after 1cm quantization).
   v=pt.astype(np.int16);valid=np.linalg.norm(np.cross((v[:,1]-v[:,0]).astype(float),(v[:,2]-v[:,0]).astype(float)),axis=1)>0
   v=v[valid];c=c[valid];pts=pts[valid];normal=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]);ny=np.abs(normal[:,1])/np.maximum(1e-8,np.linalg.norm(normal,axis=1));y=pts[:,:,1].mean(axis=1)
   tags=np.full(len(v),2,dtype=np.uint8);rough=mat.get('pbrMetallicRoughness',{}).get('roughnessFactor',.75)
   if any(x in label for x in ['glass','fenster','window','verglas']):tags[:]=3
   elif any(x in label for x in ['metal','rahmen','frame','gutter','pipe','steel','stahl','rail']):tags[:]=4
   elif any(x in label for x in ['brick','ziegel','klinker']):tags[:]=1
   elif any(x in label for x in ['roof','dach','tile','shingle']):tags[:]=5
   elif any(x in label for x in ['wood','holz']):tags[:]=6
   elif any(x in label for x in ['stone','concrete','plaster','putz','beton','stone']):tags[:]=2
   elif not label:
    tags[(c[:,2]>c[:,0]*1.13)&(c[:,1]>c[:,0]*1.08)&(ny<.65)]=3
    tags[(c.max(1)<.38)&(ny<.65)&(tags!=3)]=4
    tags[(c[:,0]>c[:,2]*1.20)&(c[:,0]>c[:,1]*1.05)&(ny<.6)&(tags==2)]=1
    tags[(ny>.36)&(y>h*.83)&(tags==2)]=5
   rec=np.zeros(len(v),dtype=[('p','<i2',(3,3)),('rgb','u1',(3,)),('tag','u1')]);rec['p']=v;rec['rgb']=np.rint(c*255).astype(np.uint8);rec['tag']=tags
   buf.append(rec);tris+=len(v);cats.update(map(int,tags))
  model=np.concatenate(buf)
  packed=gzip.compress(model.tobytes(),compresslevel=6,mtime=0);records.append((str(i),packed,tris));count+=tris;report[str(i)]={'name':name,'triangles':tris,'source_span':list(map(float,span)),'scale':list(map(float,scale)),'materials':dict(cats)}
  if len(records)%50==0:print('models',len(records),'triangles',count,flush=True)
 # Small independent packs for range reads and GitHub blob size limits.
 groups=[];curr=[];size=0
 for rec in records:
  if curr and size+len(rec[1])>1_300_000:groups.append(curr);curr=[];size=0
  curr.append(rec);size+=len(rec[1])
 if curr:groups.append(curr)
 for old in ROOT.glob('wc_world_detail_*.pack'):old.unlink()
 for k,group in enumerate(groups):
  idx={};body=[];o=0
  for id,b,n in group:idx[id]=[o,len(b),n];body.append(b);o+=len(b)
  head=json.dumps(idx,separators=(',',':')).encode();(ROOT/f'wc_world_detail_{k:02}.pack').write_bytes(struct.pack('<I',len(head))+head+b''.join(body))
 manifest={'version':1,'source_sha256':hashlib.sha256(blob).hexdigest(),'models':report,'missing':missing,'triangles':count,'packs':len(groups)}
 (ROOT/'wc_world_detail.json').write_text(json.dumps(manifest,separators=(',',':')))
 print('done',len(report),'exact models',count,'source triangles',len(groups),'packs','bytes',sum((ROOT/f'wc_world_detail_{k:02}.pack').stat().st_size for k in range(len(groups))), 'missing',missing,flush=True)
if __name__=='__main__':pack(pathlib.Path(sys.argv[1]))

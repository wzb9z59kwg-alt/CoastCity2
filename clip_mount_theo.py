"""Conform the original Mount Theo height field to the real V12 mainland mesh.
No new land triangles, road geometry or building placements are generated.
Usage: python clip_mount_theo.py Wurst_City_V12_Gelaende_Strassen.glb Alpenberg_2400hm.glb out
"""
import sys, json, struct, hashlib, io
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from matplotlib.tri import Triangulation
from PIL import Image
from wc_geometry import load,arr,prim
from copy import deepcopy

CENTER=np.array([12800.,-9000.])
LO=CENTER-[3400,3000]; HI=CENTER+[3400,3000]
SUMMIT=CENTER+[-247.9166717529297,-229.1666717529297]
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def boundary(v,f):
 edges=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
 u,c=np.unique(edges,axis=0,return_counts=True)
 return v[u[c==1]][:,:,[0,2]]
def distance_edges(xz,edges):
 # exact nearest segment distance. Restrict candidates by segment center and
 # half length, using a conservative radius derived from the nearest center.
 a=edges[:,0];ab=edges[:,1]-a;length=np.linalg.norm(ab,axis=1);mid=a+ab/2
 tree=cKDTree(mid); ds,ids=tree.query(xz,k=min(24,len(edges)))
 q=xz[:,None,:]-a[ids]; w=ab[ids];t=np.clip((q*w).sum(-1)/(w*w).sum(-1),0,1)
 dist=np.linalg.norm(q-t[:,:,None]*w,axis=-1).min(axis=1)
 # If any omitted center might contain a closer point, calculate all segments.
 ambiguous=ds[:,-1]-length.max()/2<dist
 for idx in np.flatnonzero(ambiguous):
  candidates=tree.query_ball_point(xz[idx],dist[idx]+length.max()/2+1e-6)
  q=xz[idx]-a[candidates];w=ab[candidates];t=np.clip((q*w).sum(-1)/(w*w).sum(-1),0,1)
  dist[idx]=np.linalg.norm(q-t[:,None]*w,axis=-1).min()
 return dist
def refine(v,f,c):
 # Conforming midpoint subdivision; faces sharing a split edge use that same vertex.
 tri=v[f][:,:,[0,2]]
 marked=np.all(tri.max(1)>=LO-[100,100],axis=1)&np.all(tri.min(1)<=HI+[100,100],axis=1)
 e=np.sort(np.stack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1),axis=2)
 unique,inv=np.unique(e.reshape(-1,2),axis=0,return_inverse=True);inv=inv.reshape(-1,3)
 split=np.zeros(len(unique),bool);split[inv[marked].ravel()]=True
 ids=np.full(len(unique),-1,dtype=np.int64);ids[split]=np.arange(len(v),len(v)+split.sum())
 v=np.vstack([v,v[unique[split]].mean(1)]);c=np.vstack([c,c[unique[split]].mean(1)])
 m=ids[inv];mask=(m>=0)@np.array([1,2,4]);pts=np.column_stack([f,m]);parts=[]
 # CCW in original Y-up winding; midpoint indexes 3=AB,4=BC,5=CA.
 patterns={0:[[0,1,2]],1:[[0,3,2],[3,1,2]],2:[[1,4,0],[4,2,0]],4:[[2,5,1],[5,0,1]],3:[[1,4,3],[0,3,2],[3,4,2]],6:[[2,5,4],[1,4,0],[4,5,0]],5:[[0,3,5],[2,5,1],[5,3,1]],7:[[0,3,5],[3,1,4],[5,4,2],[3,4,5]]}
 for k,pat in patterns.items():
  g=pts[mask==k]
  for t in pat:parts.append(g[:,t])
 return v,np.concatenate(parts),c
def insert_summit(v,f,c):
 xz=v[f][:,:,[0,2]];cand=np.flatnonzero(np.all(xz.min(1)<=SUMMIT,axis=1)&np.all(xz.max(1)>=SUMMIT,axis=1))
 for i in cand:
  t=xz[i];w=np.linalg.solve(np.stack([t[1]-t[0],t[2]-t[0]],axis=1),SUMMIT-t[0]);w=np.r_[1-w.sum(),w]
  if min(w)>=-1e-8:
   a,b,d=f[i];n=len(v);v=np.vstack([v,[SUMMIT[0],w@v[f[i],1],SUMMIT[1]]]);c=np.vstack([c,w@c[f[i]]]);f=np.vstack([np.delete(f,i,axis=0),[[a,b,n],[b,d,n],[d,a,n]]]);return v,f,c
 raise ValueError('summit is not on mainland')
class GLB:
 def __init__(self,d=None,b=b''):
  self.d=deepcopy(d) if d else dict(asset={'version':'2.0','generator':'Wurst City original mainland conforming terrain'},scene=0,scenes=[{'nodes':[]}],nodes=[],meshes=[],accessors=[],bufferViews=[],buffers=[{}]);self.b=bytearray(b)
 def add(self,a,target,kind,normalized=False):
  a=np.ascontiguousarray(a);self.b.extend(b'\0'*(-len(self.b)%4));offset=len(self.b);self.b.extend(a.tobytes());self.d['bufferViews'].append(dict(buffer=0,byteOffset=offset,byteLength=a.nbytes,target=target))
  t={'float32':5126,'uint32':5125,'uint8':5121}[a.dtype.name];ac=dict(bufferView=len(self.d['bufferViews'])-1,componentType=t,count=len(a),type=kind)
  if normalized:ac['normalized']=True
  if kind=='VEC3' and t==5126:ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  self.d['accessors'].append(ac);return len(self.d['accessors'])-1
 def mp(self,v,f,c):
  return dict(attributes={'POSITION':self.add(v.astype('<f4'),34962,'VEC3'),'COLOR_0':self.add(np.clip(np.rint(c),0,255).astype('u1'),34962,'VEC4',True)},indices=self.add(f.astype('<u4').reshape(-1),34963,'SCALAR'),mode=4)
 def add_node(self,name,v,f,c):
  p=self.mp(v,f,c);self.d['meshes'].append(dict(primitives=[p]));self.d['nodes'].append(dict(name=name,mesh=len(self.d['meshes'])-1));self.d['scenes'][0]['nodes'].append(len(self.d['nodes'])-1)
 def save(self,path):
  self.b.extend(b'\0'*(-len(self.b)%4));self.d['buffers'][0]['byteLength']=len(self.b);j=json.dumps(self.d,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*(-len(j)%4)
  with open(path,'wb') as o:o.write(struct.pack('<III',0x46546c67,2,28+len(j)+len(self.b)));o.write(struct.pack('<II',len(j),0x4e4f534a));o.write(j);o.write(struct.pack('<II',len(self.b),0x004e4942));o.write(self.b)
def heights(xz,h):
 gx=(xz[:,0]-LO[0])/6800*576;gz=(HI[1]-xz[:,1])/6000*576
 i=np.clip(gx.astype(int),0,575);j=np.clip(gz.astype(int),0,575);u=np.clip(gx-i,0,1);v=np.clip(gz-j,0,1)
 a=h[j,i];b=h[j,i+1];c=h[j+1,i+1];d=h[j+1,i]
 return np.where(u>=v,a+(b-a)*u+(c-b)*v,a+(c-d)*u+(d-a)*v)
def main():
 world,mountain,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True,parents=True)
 d,b=load(world); md,mb=load(mountain);mnode=md['nodes'][0];mp,mv,mf=prim(md,mb,mnode); h=mv[:,1].reshape(577,577)
 main_i=next(i for i,n in enumerate(d['nodes']) if n.get('name')=='V12_3_Gelaende_Hauptinsel');node=d['nodes'][main_i];p,ov,of=prim(d,b,node);oc=arr(d,b,p['attributes']['COLOR_0']).astype(float);edges=boundary(ov,of)
 v,f,c=ov.copy(),of.copy(),oc.copy()
 for _ in range(2):v,f,c=refine(v,f,c)
 v,f,c=insert_summit(v,f,c)
 original_y=v[:,1].copy()
 ix=np.flatnonzero(np.all(v[:,[0,2]]>=LO,axis=1)&np.all(v[:,[0,2]]<=HI,axis=1));xz=v[ix][:,[0,2]]
 coast=distance_edges(xz,edges);edge=np.min(np.minimum(xz-LO,HI-xz),axis=1);weight=smooth(edge/450)*smooth(coast/350)
 newh=heights(xz,h);v[ix,1]=(1-weight)*v[ix,1]+weight*newh
 # Original mountain's actual albedo, sampled at the original UV coordinates.
 img=md['images'][md['textures'][md['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']];bv=md['bufferViews'][img['bufferView']];rgb=np.array(Image.open(io.BytesIO(mb[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']])).convert('RGB'))
 u=np.clip(np.rint((xz[:,0]-LO[0])/6800*(rgb.shape[1]-1)).astype(int),0,rgb.shape[1]-1);t=np.clip(np.rint((xz[:,1]-LO[1])/6000*(rgb.shape[0]-1)).astype(int),0,rgb.shape[0]-1)
 c[ix,:3]=(1-weight[:,None])*c[ix,:3]+weight[:,None]*rgb[t,u]
 # Exact peak from original source, no coordinate outside mainland topology.
 assert abs(v[-1,1]-2400)<.01,(v[-1],weight[-1])
 area=lambda q,ff:np.cross(q[ff[:,1]]-q[ff[:,0]],q[ff[:,2]]-q[ff[:,0]])[:,1]
 assert np.all(area(v,f)>0)
 assert abs(area(v,f).sum()/area(ov,of).sum()-1)<1e-10
 assert np.max(v[:,1])<=2400.0001
 # Existing original world stays intact: only mainland primitive changes.
 full=GLB(d,b);full.d['nodes'][main_i].pop('matrix',None)
 full.d['meshes'][node['mesh']]['primitives'][0]=full.mp(v,f,c)
 native=GLB();native.add_node(node['name'],v,f,c)
 for n in d['nodes']:
  if n.get('name') in ['V12_3_Gelaende_Luxusinsel','V12_3_Gelaende_Stuntinsel']:
   q,sv,sf=prim(d,b,n);sc=arr(d,b,q['attributes']['COLOR_0']);native.add_node(n['name'],sv,sf,sc)
 native.save(out/'v12-terrain-only.glb')
 full.save(out/'Wurst_City_V12_Mount_Theo_Zugeschnitten.glb')
 # A compact exact collision mask is derived from original mainland boundaries.
 np.savez_compressed(out/'mount-theo-audit.npz',v=v,f=f,old_v=ov,old_f=of,edges=edges)
 report=dict(originalMainlandTriangles=len(of),correctedMainlandTriangles=len(f),sourceBuildingNodes=sum('Gebaeude' in n.get('name','') for n in d['nodes']),originalRoadNodes=sum('Strassennetz' in n.get('name','') for n in d['nodes']),summit=v[-1].tolist(),affectedVertices=int(np.sum(weight>0)),coastalBoundarySegments=len(edges),projectedLandAreaOriginalM2=float(area(ov,of).sum()/2),projectedLandAreaCorrectedM2=float(area(v,f).sum()/2),maxBoundaryHeightChange=float(np.max(np.abs(v[ix,1]-original_y[ix])[coast<1e-6])) if np.any(coast<1e-6) else 0)
 (out/'mount-theo-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()

"""Original GLB geometry readers and generated GLB tile writer."""
import json,struct
import numpy as np
from scipy.spatial.transform import Rotation
from matplotlib.tri import Triangulation,LinearTriInterpolator

def glb(p):
 with open(p,'rb') as f:
  f.seek(12);n,t=struct.unpack('<II',f.read(8));assert t==0x4e4f534a;d=json.loads(f.read(n));n,t=struct.unpack('<II',f.read(8));return d,f.read(n)

def mat(n):
 if 'matrix' in n:return np.array(n['matrix']).reshape(4,4,order='F')
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);return m

def tr(p,m):return p@m[:3,:3].T+m[:3,3]

def terrain(d,b):
 def arr(i):
  a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);k={'SCALAR':1,'VEC3':3}[a['type']];return np.ndarray((a['count'],k),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize)).copy()
 n=next(n for n in d['nodes'] if n['name']=='V12_3_Gelaende_Hauptinsel');p=d['meshes'][n['mesh']]['primitives'][0];v=tr(arr(p['attributes']['POSITION']),mat(n));f=arr(p['indices']).reshape(-1,3);return LinearTriInterpolator(Triangulation(v[:,0],v[:,2],f),v[:,1])

def load_mainland(path):
    with open(path,'rb') as f:
        magic,version,total=struct.unpack('<III',f.read(12)); assert magic==0x46546c67 and version==2
        n,t=struct.unpack('<II',f.read(8)); assert t==0x4e4f534a; doc=json.loads(f.read(n)); n,t=struct.unpack('<II',f.read(8)); assert t==0x004e4942; data=f.read(n)
    def arr(i):
        a=doc['accessors'][i]; v=doc['bufferViews'][a['bufferView']]; dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]); k={'SCALAR':1,'VEC3':3}[a['type']]
        return np.ndarray((a['count'],k),dtype=dt,buffer=data,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize)).copy()
    node=next(n for n in doc['nodes'] if n['name']=='V12_3_Gelaende_Hauptinsel');p=doc['meshes'][node['mesh']]['primitives'][0];v=arr(p['attributes']['POSITION']).astype(float);f=arr(p['indices']).reshape(-1,3);m=np.array(node.get('matrix',np.eye(4).ravel())).reshape(4,4,order='F');v=v@m[:3,:3].T+m[:3,3]
    return v,f

def write_glb(path,parts,origin):
    blob=bytearray();views=[];access=[];prims=[];materials=[]
    def add(a,target):
        a=np.ascontiguousarray(a);start=len(blob);blob.extend(a.tobytes());blob.extend(b'\0'*(-len(blob)%4));views.append(dict(buffer=0,byteOffset=start,byteLength=a.nbytes,target=target));v=dict(bufferView=len(views)-1,componentType=5126,count=len(a),type='VEC3');v.update(min=a.min(0).tolist(),max=a.max(0).tolist());access.append(v);return len(access)-1
    for name,color,triangles in parts:
        if not len(triangles):continue
        p=np.asarray(triangles,dtype='f4').reshape(-1,3);normal=np.cross(p[1::3]-p[::3],p[2::3]-p[::3]);norm=np.linalg.norm(normal,axis=1);keep=norm>1e-8;p=p.reshape(-1,3,3)[keep].reshape(-1,3);normal=normal[keep];norm=norm[keep];
        if not len(p):continue
        normal=np.repeat(normal/norm[:,None],3,axis=0).astype('f4');i=add(p,34962);j=add(normal,34962);materials.append(dict(name=name,pbrMetallicRoughness=dict(baseColorFactor=[*color,1],metallicFactor=0,roughnessFactor=.92)));prims.append(dict(attributes=dict(POSITION=i,NORMAL=j),material=len(materials)-1,mode=4))
    d=dict(asset=dict(version='2.0',generator='V12 surveyed paving'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,translation=origin)],meshes=[dict(primitives=prims)],materials=materials,buffers=[dict(byteLength=len(blob))],bufferViews=views,accessors=access)
    j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4);path.write_bytes(struct.pack('<III',0x46546c67,2,28+len(j)+len(blob))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(blob),0x004e4942)+blob)

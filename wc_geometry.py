import numpy as np,json,struct
from collections import Counter
def load(path):
 with open(path,'rb') as f:
  f.seek(12);n,t=struct.unpack('<II',f.read(8));d=json.loads(f.read(n));n,t=struct.unpack('<II',f.read(8));return d,f.read(n)
def arr(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],k),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize)).copy()
def prim(d,b,node):
 p=d['meshes'][node['mesh']]['primitives'][0];v=arr(d,b,p['attributes']['POSITION']);f=arr(d,b,p['indices']).reshape(-1,3)
 m=np.array(node.get('matrix',np.eye(4).ravel())).reshape(4,4,order='F');v=v@m[:3,:3].T+m[:3,3]
 return p,v,f
if __name__=='__main__':
 for path in ['originals/Wurst_City_V12_Gelaende_Strassen.glb','originals/Alpenberg_2400hm.glb']:
  d,b=load(path);print(path, list(d.keys()),'root',d['nodes'][0].keys()); print(Counter(n.get('name','').split('_')[0] for n in d['nodes']).most_common(10))
  for node in d['nodes']:
   if 'Gelaende' in node.get('name','') or path.endswith('2400hm.glb'):
    p,v,f=prim(d,b,node)
    print(node['name'],v.shape,f.shape,'max y',v[v[:,1].argmax()], 'attr',p['attributes'],'material',p.get('material'), 'range',v.min(0),v.max(0))
    print('primitive',p)

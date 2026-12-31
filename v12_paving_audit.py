"""Audit actual GLB output and build a loadable manifest. No source modification."""
import json,struct,sys,math,collections,hashlib
from pathlib import Path
import numpy as np,shapely as s
from shapely import STRtree

def audit(roadsfile,out):
    roads=json.loads(roadsfile.read_text())['roads'];lines=s.linestrings(np.array([[r['points'][0][::2],r['points'][-1][::2]] for r in roads]));tree=STRtree(s.buffer(lines,[r['width']/2+r['sidewalk'] for r in roads],quad_segs=6));bbox=s.total_bounds(tree.geometries);tile=512;expected=set()
    for x in range(math.floor(bbox[0]/tile),math.ceil(bbox[2]/tile)):
      for z in range(math.floor(bbox[1]/tile),math.ceil(bbox[3]/tile)):
        if len(tree.query(s.box(x*tile,z*tile,(x+1)*tile,(z+1)*tile),predicate='intersects')):expected.add(f'paving-{x}-{z}.glb')
    found={f.name:f for f in out.glob('paving-*.glb')};assert set(found)==expected,(len(expected),len(found),list(expected-set(found))[:10]);manifest=[];triangles=collections.Counter();area=0.;slopes={str(k):{'triangles':0,'areaM2':0.} for k in [.15,.3,1.,3.]};totalbytes=0;bad=0;worst=0.
    for name,p in sorted(found.items()):
      b=p.read_bytes();totalbytes+=len(b);magic,version,size=struct.unpack_from('<III',b);assert magic==0x46546c67 and version==2 and size==len(b);j,t=struct.unpack_from('<II',b,12);assert t==0x4e4f534a;d=json.loads(b[20:20+j]);nb,t=struct.unpack_from('<II',b,20+j);assert t==0x004e4942 and 28+j+nb==len(b);o=d['nodes'][0]['translation'];filetri={}
      assert name==f'paving-{int(o[0]/tile)}-{int(o[2]/tile)}.glb'
      for primitive in d['meshes'][0]['primitives']:
        a=d['accessors'][primitive['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']];p0=np.frombuffer(b,dtype='<f4',count=a['count']*3,offset=28+j+v.get('byteOffset',0)).reshape(-1,3,3).astype(float);assert np.isfinite(p0).all();assert (p0[:,:,[0,2]]>=-.0001).all() and (p0[:,:,[0,2]]<=tile+.0001).all();nr=np.cross(p0[:,1]-p0[:,0],p0[:,2]-p0[:,0]);bad+=int((np.linalg.norm(nr,axis=1)<=1e-8).sum());m=d['materials'][primitive['material']]['name'];filetri[m]=len(p0);triangles[m]+=len(p0)
        if m=='Asphalt':
          ar=np.abs(nr[:,1])/2;sl=np.hypot(nr[:,0],nr[:,2])/np.maximum(np.abs(nr[:,1]),1e-12);area+=float(ar.sum());worst=max(worst,float(sl.max()));assert (nr[:,1]>0).all()
          for k,v in slopes.items():
            mask=sl>float(k);v['triangles']+=int(mask.sum());v['areaM2']+=float(ar[mask].sum())
      manifest.append(dict(file=name,origin=o,triangles=filetri,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
    result=dict(tileSize=tile,tiles=len(manifest),roadSections=len(roads),triangles=dict(triangles),bytes=totalbytes,degenerateTriangles=bad,asphaltAreaM2=area,asphaltSlopeAudit=slopes,maxTriangleSlope=worst,limitations=['Steep triangles remain; drivable surface not fully verified','No curb ramps, lane markings, live gameplay or iPad test','No secondary-island road export'],files=manifest);assert not bad;(out/'manifest.json').write_text(json.dumps(result,separators=(',',':')));print({k:v for k,v in result.items() if k!='files'},flush=True)
if __name__=='__main__':audit(Path(sys.argv[1]),Path(sys.argv[2]))

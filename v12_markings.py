"""Create marking overlays clipped to real asphalt triangles, preserving their slope."""
import argparse,collections,json,math,hashlib,time
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from v12_source_geometry import glb,write_glb

def road_marks(roads):
    degrees=collections.Counter();widths=collections.defaultdict(float)
    for r in roads:
        for k in ('a','b'):degrees[r[k]]+=1;widths[r[k]]=max(widths[r[k]],r['width']/2)
    ends=np.array([[r['points'][0][::2],r['points'][-1][::2]] for r in roads]);tree=STRtree(s.buffer(s.linestrings(ends),np.array([r['width']/2 for r in roads]),quad_segs=1));return ends,tree,degrees,widths

def marks(r,ends,degree,widths):
    a,b=ends;delta=b-a;L=np.linalg.norm(delta);d=delta/L;n=np.array([-d[1],d[0]]);half=r['width']/2
    pads=[max(5.,widths[r[k]]+4.) if degree[r[k]]>=3 else 3. for k in ('a','b')]
    result=[]
    def rect(lo,hi,side1,side2):
        if hi-lo>0.02 and side2-side1>0.02:result.append(a+np.array([[lo,side1],[hi,side1],[hi,side2],[lo,side2]])@np.stack([d,n]))
    lo,hi=pads[0]+3.,L-pads[1]-3.
    if hi>lo:
        # Outer lane boundaries, center dash and optional overtaking-lane boundaries.
        for edge in (-half+.19,half-.19):rect(lo,hi,edge-.065,edge+.065)
        offsets=[0.] if r['lanes']==2 else [-3.25,0.,3.25]
        for v in offsets:
            for k in np.arange(lo,hi,9.):rect(k,min(k+3.,hi),v-.075,v+.075)
    if L>sum(pads)+10:
        for k,p in zip(('a','b'),pads):
            if degree[r[k]]<3:continue
            start=p if k=='a' else L-p-3.
            for v in np.arange(-half+.35,half-.45,.85):rect(start,start+3.,v,min(v+.43,half-.3))
    return result

def asphalt(path):
    d,b=glb(path);o=np.array(d['nodes'][0]['translation']);p=next((x for x in d['meshes'][0]['primitives'] if d['materials'][x['material']]['name']=='Asphalt'),None)
    if p is None:return o,np.empty((0,3,3))
    a=d['accessors'][p['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']];return o,np.frombuffer(b,dtype='<f4',count=a['count']*3,offset=v.get('byteOffset',0)).reshape(-1,3,3).astype(float)

def overlay(t,shape):
    if shape.is_empty or not len(t):return np.empty((0,3,3)),0
    xz=t[:,:,[0,2]];poly=s.polygons(xz);ix=STRtree(poly).query(shape,predicate='intersects')
    if not len(ix):return np.empty((0,3,3)),0
    parts,owner=s.get_parts(s.intersection(poly[ix],shape),return_index=True);keep=(s.get_type_id(parts)==3)&(s.area(parts)>1e-8);parts=parts[keep];owner=owner[keep]
    if not len(parts):return np.empty((0,3,3)),0
    tri,j=s.get_parts(s.constrained_delaunay_triangles(parts),return_index=True);keep=s.area(tri)>1e-8;tri=tri[keep];j=j[keep]
    if not len(tri):return np.empty((0,3,3)),0
    a=s.get_coordinates(tri).reshape(-1,4,2)[:,:3];src=t[ix[owner[j]]];normal=np.cross(src[:,1]-src[:,0],src[:,2]-src[:,0]);h=src[:,0,1,None]-(normal[:,0,None]*(a[:,:,0]-src[:,0,0,None])+normal[:,2,None]*(a[:,:,1]-src[:,0,2,None]))/normal[:,1,None];v=np.stack([a[:,:,0],h+.018,a[:,:,1]],axis=2).astype('f4');n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);valid=np.abs(n[:,1])>1e-8;v=v[valid];n=n[valid];flip=n[:,1]<0;v[flip]=v[flip][:,[0,2,1]];return v,float(s.area(tri).sum())

def build(roadfile,paving,out,region=None):
    out.mkdir(parents=True,exist_ok=True);roads=json.loads(roadfile.read_text())['roads'];ends,tree,degrees,widths=road_marks(roads);m=json.loads((paving/'manifest.json').read_text());files=[];start=time.time();total=0;area=0.
    for f in m['files']:
        x,_,z=f['origin'];tile=s.box(x,z,x+512,z+512)
        if region and not (x<region[2] and x+512>region[0] and z<region[3] and z+512>region[1]):continue
        ids=tree.query(tile,predicate='intersects');polys=[]
        for i in ids:polys.extend(marks(roads[i],ends[i],degrees,widths))
        if not polys:continue
        # Convert the marks to the local tile coordinate system before intersecting.
        shape=s.union_all(s.polygons(np.asarray(polys)-[x,z]));o,t=asphalt(paving/f['file']);assert np.allclose(o,[x,0,z]);v,a=overlay(t,shape)
        if not len(v):continue
        name=f['file'].replace('paving-','marking-');write_glb(out/name,[('RoadPaint',(.83,.82,.76),v)],o.tolist());files.append(dict(file=name,origin=o.tolist(),triangles=len(v),areaM2=a,sha256=hashlib.sha256((out/name).read_bytes()).hexdigest()));total+=len(v);area+=a
    result=dict(tileSize=512,region=region,tiles=len(files),triangles=total,areaM2=area,paintOffsetMetres=.018,files=files);(out/'manifest.json').write_text(json.dumps(result,separators=(',',':')));print({k:v for k,v in result.items() if k!='files'},'seconds',round(time.time()-start,2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('roadfile',type=Path);p.add_argument('paving',type=Path);p.add_argument('out',type=Path);p.add_argument('--region',nargs=4,type=float);a=p.parse_args();build(a.roadfile,a.paving,a.out,a.region)

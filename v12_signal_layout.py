"""Locate traffic signals on the corrected V12 sidewalk meshes."""
import argparse,collections,functools,json,math
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from v12_source_geometry import glb
from v12_signal_policy import filter_signals
SIZE=512
RADIUS=.24

def sidewalk_tile(path):
    doc,buf=glb(path);o=doc['nodes'][0]['translation'];faces=[]
    for p in doc['meshes'][0]['primitives']:
        if doc['materials'][p['material']]['name']!='Gehweg':continue
        a=doc['accessors'][p['attributes']['POSITION']];v=doc['bufferViews'][a['bufferView']]
        faces.append(np.frombuffer(buf,dtype='<f4',count=a['count']*3,offset=v.get('byteOffset',0)).reshape(-1,3,3).astype(float))
    t=np.concatenate(faces) if faces else np.empty((0,3,3));polys=s.polygons(t[:,:,[0,2]])
    return o,t,polys,STRtree(polys)

def build(roadsfile,paving,out):
    roads=json.loads(roadsfile.read_text())['roads'];nodes=collections.defaultdict(list)
    for r in roads:
        nodes[r['a']].append((r,True));nodes[r['b']].append((r,False))
    @functools.lru_cache(maxsize=32)
    def tile(x,z):
        p=paving/f'paving-{x}-{z}.glb';return sidewalk_tile(p) if p.exists() else None
    def probe(x,z):
        ix,iz=math.floor(x/SIZE),math.floor(z/SIZE);t0=tile(ix,iz)
        if t0 is None:return None
        o,t,polys,tree=t0;u,v=x-o[0],z-o[2]
        if min(u,v,SIZE-u,SIZE-v)<RADIUS:return None
        circle=s.buffer(s.Point(u,v),RADIUS,quad_segs=8);i=tree.query(circle,predicate='intersects')
        if not len(i) or not s.covers(s.union_all(polys[i]),circle):return None
        hits=tree.query(s.Point(u,v),predicate='intersects')
        if not len(hits):return None
        tri=t[hits];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);h=tri[:,0,1]-(n[:,0]*(u-tri[:,0,0])+n[:,2]*(v-tri[:,0,2]))/n[:,1]
        return float(h.max())
    records=[];missing=[];occupied=collections.defaultdict(list)
    def free(x,z):
        ix,iz=math.floor(x/2),math.floor(z/2)
        return all(math.hypot(x-u,z-v)>=.9 for i in range(ix-1,ix+2) for j in range(iz-1,iz+2) for u,v in occupied[i,j])
    candidates=[]
    for node,arcs in nodes.items():
        if len(arcs)<3:continue
        for r,at_a in sorted(arcs,key=lambda a:a[0]['id']):
            p=np.array(r['points'] if at_a else r['points'][::-1],float);d=p[-1,[0,2]]-p[0,[0,2]];length=float(np.linalg.norm(d));d/=length
            candidates.append((math.floor(p[0,0]/SIZE),math.floor(p[0,2]/SIZE),node,r,p,d,length))
    candidates.sort(key=lambda q:(q[0],q[1],q[2],q[3]['id']))
    for _,_,node,r,p,d,length in candidates:
        origin=p[0,[0,2]];right=np.array([-d[1],d[0]])
        margin=min(float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum())*.34,max(7.,r['lanes']*1.625+3))
        found=None
        for delta in [-2.,-3.,-4.,-1.,0.,1.,2.,3.,5.,8.,12.]:
            along=max(2.,margin+delta)
            if along>min(length*.45,margin+12):continue
            for lateral in [0.65,0.95,1.25,1.55,0.4]:
                if lateral>r['sidewalk']-RADIUS:continue
                x,z=origin+d*along+right*(r['width']/2+lateral)
                if not free(x,z):continue
                h=probe(x,z)
                if h is None:continue
                found=[node,r['id'],float(x),h,float(z),math.atan2(d[0],d[1])];break
            if found:break
        if found:
            records.append(found);occupied[math.floor(found[2]/2),math.floor(found[4]/2)].append((found[2],found[4]))
        else:missing.append([node,r['id']])
    out.mkdir(parents=True,exist_ok=True);chunks=collections.defaultdict(list)
    for row in records:chunks[math.floor(row[2]/SIZE),math.floor(row[4]/SIZE)].append(row)
    entries=[]
    for (x,z),rows in sorted(chunks.items()):
        name=f'signals-{x}-{z}.json';(out/name).write_text(json.dumps(rows,separators=(',',':'),allow_nan=False));entries.append(dict(file=name,key=f'{x},{z}',origin=[x*SIZE,0,z*SIZE],count=len(rows)))
    report=dict(tileSize=SIZE,controlledJunctions=sum(len(a)>=3 for a in nodes.values()),expectedApproaches=len(candidates),placed=len(records),missing=len(missing),footprintRadius=RADIUS,files=entries)
    (out/'manifest.json').write_text(json.dumps(report,separators=(',',':')));(out/'missing.json').write_text(json.dumps(missing,separators=(',',':')))
    print({k:v for k,v in report.items() if k!='files'},flush=True)
    filter_signals(roadsfile,out,out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('roads',type=Path);p.add_argument('paving',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.roads,a.paving,a.out)

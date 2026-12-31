"""Read-only local streamed Wurst City V14 geometry. No network tile provider."""
from pathlib import Path
import math, gzip, json, struct, threading, functools, re, hashlib
HERE=Path(__file__).resolve().parent
TILE=512
LIMITS=(-25000,-20000,25000,20000)
def size_for(z):return TILE if z==14 else TILE*8
def clip_poly(poly,b):
    # Clip each original land triangle (convex), so concave shorelines cannot
    # create artificial land across rivers or channels.
    for axis,limit,sign in ((0,b[0],1),(0,b[2],-1),(1,b[1],1),(1,b[3],-1)):
        out=[]
        if not poly:break
        a=poly[-1];ap=(a[axis]-limit)*sign>=-1e-8
        for q in poly:
            qp=(q[axis]-limit)*sign>=-1e-8
            if ap!=qp:
                f=(limit-a[axis])/(q[axis]-a[axis]);out.append([a[0]+(q[0]-a[0])*f,a[1]+(q[1]-a[1])*f])
            if qp:out.append(q)
            a,ap=q,qp
        poly=out
    return [[round(x,3),round(z,3)] for x,z in poly]
def clip_line(a,b,rect):
    # Liang-Barsky parameter interval, keeping original deck elevation.
    x,z,y=a;dx,dz,dy=b[0]-x,b[1]-z,b[2]-y;lo,hi=0.,1.
    for p,q in ((-dx,x-rect[0]),(dx,rect[2]-x),(-dz,z-rect[1]),(dz,rect[3]-z)):
        if abs(p)<1e-10:
            if q<0:return None
            continue
        r=q/p
        if p<0:lo=max(lo,r)
        else:hi=min(hi,r)
        if lo>=hi:return None
    return [[round(x+dx*t,3),round(z+dz*t,3),round(y+dy*t,3)] for t in (lo,hi)]
def tiles_for(bounds,s):
    for x in range(math.floor(bounds[0]/s),math.floor(bounds[2]/s)+1):
        for z in range(math.floor(bounds[1]/s),math.floor(bounds[3]/s)+1):yield x,z
def landmark_approach_roads():
    # Existing terminal road vertices exactly match the original V14 map.
    # Inlet faces east at the shoreline; stunt park entrance faces south.
    out=[]
    for (x,z),(X,Z),width,end in [((15000,-6285.71),(15000,-8050),8,.255),((16653.85,-2133.33),(18290,-2133.33),8,.39)]:
        n=math.ceil(math.hypot(X-x,Z-z)/18)
        for i in range(n):
            at=lambda t:(round((x+(X-x)*t)*100),round((z+(Z-z)*t)*100),round((.20+(end-.20)*t)*100))
            a=at(i/n);b=at((i+1)/n);out.append([*a,*b,width*100,0])
    return out

def halfplane(poly,a,b,keep_inside):
    if not poly:return []
    def side(p):return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
    out=[];p=poly[-1];v=side(p);pin=(v>=-1e-8 if keep_inside else v<=1e-8)
    for q in poly:
        w=side(q);qin=(w>=-1e-8 if keep_inside else w<=1e-8)
        if qin!=pin and abs(v-w)>1e-12:
            t=v/(v-w);out.append([p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t])
        if qin:out.append(q)
        p,v,pin=q,w,qin
    return out

def harbor_surface_cut(land,bounds,center):
    x,z=center
    if bounds[2]<x-310 or bounds[0]>x+310 or bounds[3]<z-200 or bounds[1]>z+200:return land
    # Difference against the matching 96-sided model footprint. Keep the
    # surrounding island, but remove grass covering the original harbor water.
    oval=[[x+310*math.cos(i*math.tau/96),z+200*math.sin(i*math.tau/96)] for i in range(96)]
    output=[]
    for poly in land:
        inner=poly
        for i,a in enumerate(oval):
            b=oval[(i+1)%len(oval)]
            exterior=halfplane(inner,a,b,False)
            if len(exterior)>=3:output.append([[round(q[0],3),round(q[1],3)] for q in exterior])
            inner=halfplane(inner,a,b,True)
            if len(inner)<3:break
    return output

class World:
    def __init__(self):
        source=(HERE/'wc_world_v14.json.gz').read_bytes()
        d=json.loads(gzip.decompress(source))
        with gzip.open(HERE/'wc_world_frontages.json.gz','rt') as f:frontages=json.load(f)
        if frontages['report']['source_sha256']!=hashlib.sha256(source).hexdigest():raise ValueError('frontage/source map mismatch')
        self.frontage_report=frontages['report'];self.original_count=len(d['rows'])
        if self.frontage_report['original_buildings']!=self.original_count or self.frontage_report['added_buildings']!=len(frontages['rows']):raise ValueError('frontage row count mismatch')
        self.assets=d['meta'];self.airport=d['airport'];self.report={**d['report'],'original_buildings':self.original_count,'buildings':self.original_count+len(frontages['rows']),'frontages':self.frontage_report};self.spawn=[2646.695,-188.123]
        self.landmarks=json.loads((HERE/'wc_landmarks.json').read_text())
        self.land={14:{},11:{}};self.roads={14:{},11:{}};self.houses={}
        for poly in d['land']:
            p=[[x/100,z/100] for x,z in poly];bounds=(min(q[0] for q in p),min(q[1] for q in p),max(q[0] for q in p),max(q[1] for q in p))
            for z in (14,11):
                s=size_for(z)
                for k in tiles_for(bounds,s):self.land[z].setdefault(k,[]).append(p)
        for row in d['roads']+landmark_approach_roads():
            x,Z,y,X,W,Y,w,kind=row;a=[x/100,Z/100,y/100];b=[X/100,W/100,Y/100];bounds=(min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]));r=(a,b,w/100,kind)
            for z in (14,11):
                s=size_for(z)
                pad=w/200+2.6 if z==14 else 0
                footprint=(bounds[0]-pad,bounds[1]-pad,bounds[2]+pad,bounds[3]+pad)
                for k in tiles_for(footprint,s):self.roads[z].setdefault(k,[]).append(r)
        for added,group in ((False,d['rows']),(True,frontages['rows'])):
          for row in group:
            i,x,z,a,sx,sz=row;x/=100;z/=100;a/=100000;sx/=10000;sz/=10000
            n,kind,w,h,depth,_=self.assets[i];w*=sx;depth*=sz
            rx=(abs(math.cos(a))*w+abs(math.sin(a))*depth)/2;rz=(abs(math.sin(a))*w+abs(math.cos(a))*depth)/2
            # index footprint-overlapping tiles for collision even across a boundary.
            for k in tiles_for((x-rx,z-rz,x+rx,z+rz),TILE):
                self.houses.setdefault(k,[]).append([i,x,z,a,round(w,4),h,round(depth,4),math.floor(x/TILE)==k[0] and math.floor(z/TILE)==k[1],added])
    @functools.lru_cache(maxsize=64)
    def tile(self,z,x,y):
        s=size_for(z);b=[x*s,y*s,(x+1)*s,(y+1)*s]
        if b[2]<LIMITS[0]-s or b[0]>LIMITS[2]+s or b[3]<LIMITS[1]-s or b[1]>LIMITS[3]+s:raise ValueError('outside map')
        land=[p for r in self.land[z].get((x,y),[]) if len(p:=clip_poly(r,b))>=3]
        roads=[];road_mask=[]
        for a,q,w,kind in self.roads[z].get((x,y),[]):
            if z==14:road_mask.append([a,q,w,kind])
            line=clip_line(a,q,b)
            if line:roads.append([line[0],line[1],w,kind])
        houses=self.houses.get((x,y),[]) if z==14 else []
        return {'tx':x,'ty':y,'z':z,'bounds':b,'land':land,'renderLand':harbor_surface_cut(land,b,self.landmarks['harbor']['center']), 'roads':roads,'roadMask':road_mask,'houses':houses}
_lock=threading.Lock();_world=None
def world():
    global _world
    if _world is None:
        with _lock:
            if _world is None:_world=World()
    return _world
@functools.lru_cache(maxsize=32)
def pack_index(path):
    with open(path,'rb') as f:n=struct.unpack('<I',f.read(4))[0];head=json.loads(f.read(n))
    return n+4,head
def asset_blob(pack,key):
    paths={'model':[HERE/'wc_world_models.pack'],'detail':sorted(HERE.glob('wc_world_detail_*.pack')),'airport':sorted(HERE.glob('wc_airport_v4_*.pack')),'landmark':[HERE/'wc_landmarks.pack']}[pack]
    for p in paths:
        base,index=pack_index(p)
        if key not in index:continue
        offset,length,triangles=index[key]
        with open(p,'rb') as f:f.seek(base+offset);raw=gzip.decompress(f.read(length))
        if len(raw)!=triangles*(22 if pack=='detail' else 21):raise ValueError('asset pack corrupt')
        return raw
    return None
@functools.lru_cache(maxsize=1)
def detail_models():
    p=HERE/'wc_world_detail.json'
    return sorted(map(int,json.loads(p.read_text())['models'])) if p.exists() else []
def route(path):
    # Strict paths, no arbitrary filesystem reads.
    try:
        if path=='/api/wc-world/meta':
            w=world();return 200,{'assets':w.assets,'airport':w.airport,'spawn':w.spawn,'report':w.report,'landmarks':w.landmarks,'detailModels':detail_models()},'application/json; charset=utf-8'
        q=re.fullmatch(r'/api/wc-world/tile/(11|14)/(-?\d{1,3})/(-?\d{1,3})',path)
        if q:return 200,world().tile(*map(int,q.groups())),'application/json; charset=utf-8'
        q=re.fullmatch(r'/api/wc-world/detail/(\d{1,3})',path)
        if q:raw=asset_blob('detail',q[1]);return (200,raw,'application/octet-stream') if raw is not None else (404,{'error':'detail model'},'application/json')
        q=re.fullmatch(r'/api/wc-world/model/(\d{1,3})',path)
        if q:raw=asset_blob('model',q[1]);return (200,raw,'application/octet-stream') if raw is not None else (404,{'error':'model'},'application/json')
        q=re.fullmatch(r'/api/wc-world/airport/(-?\d{1,3})/(-?\d{1,3})',path)
        if q:raw=asset_blob('airport',q[1]+'/'+q[2]);return (200,raw,'application/octet-stream') if raw is not None else (404,{'error':'tile'},'application/json')
        q=re.fullmatch(r'/api/wc-world/landmark/(harbor|stunt)/(-?\d{1,3})/(-?\d{1,3})',path)
        if q:raw=asset_blob('landmark','/'.join(q.groups()));return (200,raw,'application/octet-stream') if raw is not None else (404,{'error':'tile'},'application/json')
    except (OSError,ValueError,KeyError):return 503,{'error':'world data unavailable'},'application/json'
    return 404,{'error':'not found'},'application/json'


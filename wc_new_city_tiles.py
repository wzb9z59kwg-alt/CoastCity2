"""Read-only opt-in Wurst City new-city tile endpoint; existing validated assets."""
import json,gzip,math,re,functools,heapq
from collections import Counter
from pathlib import Path
from wc_world_data import clip_poly,clip_line,tiles_for,size_for,TILE,detail_models,asset_blob
HERE=Path(__file__).parent
import wc_expansion_landmarks as wc_ext
from facility_walls_backend import walls_for
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def area(poly):return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1]))/2
def triangulate(poly):
    # Ear clipping on concave coastline; no fan triangles across bays.
    p=[list(v) for v in poly]
    if area(p)<0:p.reverse()
    result=[]
    while len(p)>3:
        for i,b in enumerate(p):
            a,c=p[i-1],p[(i+1)%len(p)]
            if cross(a,b,c)<=1e-8:continue
            if any(min(cross(a,b,q),cross(b,c,q),cross(c,a,q))>=-1e-8 for j,q in enumerate(p) if j not in ((i-1)%len(p),i,(i+1)%len(p))):continue
            result.append([a,b,c]);del p[i];break
        else:raise ValueError('new-city coastline is not a simple polygon')
    return result+[p]
def pointseg(p,a,b):
    dx,dz=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/(dx*dx+dz*dz or 1)))
    return math.hypot(p[0]-a[0]-dx*t,p[1]-a[1]-dz*t)
def reduce_points(pts):
    # Existing tile traffic/furniture need longer segments. Keep source junctions
    # and reduce only when the centreline deviation remains <=8 cm.
    out=[pts[0]];i=0
    while i<len(pts)-1:
        j=i+1
        for k in range(i+2,len(pts)):
            if math.dist(pts[i],pts[k])>20 or any(pointseg(p,pts[i],pts[k])>.08 for p in pts[i+1:k]):break
            j=k
        out.append(pts[j]);i=j
    return out
# North-up cartography maps X east and Z south. Grade the *real existing lots*
# toward a mixed southwest skyline, never move footprints, roads or entrances.
def skyline_smooth(a,b,x):
    t=max(0.,min(1.,(x-a)/(b-a)))
    return t*t*(3.-2.*t)
def skyline_seed(i):
    return ((i*2654435761+2246822519)&0xffffffff)/2**32
def skyline_lot(l):
    """Return effective real height and source facade profile, deterministically."""
    if l['type']=='mission':return l['height'],l['asset_profile']
    x,z=l['x'],l['z'];south=skyline_smooth(-700,1350,z);west=1.-skyline_smooth(-1050,250,x)
    rise=south*(.10+.90*west);seed=skyline_seed(l['id']+17)
    style=((l['id']*1597334677+3812015801)&0xffffffff)/2**32
    # Broad gradual variation, not a row of identical towers. Retain the east
    # industrial zone and low inner-block courtyard homes. Tall structures
    # require a compatible actual footprint; small parcels never become needles.
    base=min(l['height'],12+12*skyline_smooth(-700,500,z))
    target=base+rise**1.25*(25+105*seed**1.7)
    if l['zone']=='industrial' and x>-650:target=min(target,max(l['height'],15+18*rise))
    if l.get('courtyard'):target=min(target,7+27*rise)
    cap=min(160,7.2*min(l['w'],l['d']));target=min(target,max(12,cap))
    if rise<.02:target=min(target,13.2)
    h=round(max(4.5,target),1);p=l['asset_profile']
    # Use existing source-based architectural families, not new procedural
    # fake mesh types. Keep original mission and land-use/traffic zone identity.
    if h>=26 and p not in ('apartment','office','hotel'):
        p='apartment' if style<.48 else 'office' if style<.88 else 'hotel'
    elif h>15 and p in ('house','brick-house','stucco-house','townhouse'):
        p='apartment' if style<.72 else 'mixed-use'
    elif h<=13.2 and p in ('office','hotel') and z<-500:
        p='townhouse' if style<.55 else 'apartment'
    return h,p
class NewCityWorld:
    def __init__(self):
        d=json.loads((HERE/'wc_new_city_layout.json').read_text())
        # Preserve the original source layout (including all old coordinates) on disk.
        # Apply the independently certified, airport-free mainland overlay only here.
        with gzip.open(HERE/'wc_main_island_expansion.json.gz','rt') as f:extension=json.load(f)
        if extension.get('schema')!='wc-main-island-expansion-v1':raise ValueError('bad mainland overlay')
        d['land']=extension['land']
        for k in ('nodes','roads','lots'):d[k].extend(extension[k])
        d['airportDisabled']=True;d['harborDisabled']=True;d['newParks']=extension['parks'];d['districtLabels']=extension['labels'];d['courtyardPaths']=extension.get('courtyardPaths',[])
        # The former airport gate and public square retain their exact coordinates,
        # but are ordinary civic facilities now, never an airport marker or access.
        for r in d['roads']:
            if r.get('gate')=='Airport':r['gate']='Südplatz'
            elif r.get('gate')=='Harbor':r['gate']='Ostplatz'
        for r in d['reserves']:
            if r['name']=='Airport':r['name']='Südplatz'
            elif r['name']=='Harbor':r['name']='Ostplatz'
        for m in d['missions']:
            if m['type']=='airport':m.update(name='SÜDPLATZ',type='park')
            elif m['type']=='harbor':m.update(name='OSTPLATZ',type='cafe')
        for l in d['lots']:
            if l['zone'] in ('airport','port'):l['zone']='coastal'
            if l.get('mission','')=='HARBOR OFFICE':l['mission']='OSTPLATZ BÜRO'
        # Update effective streamed massing only; original source files and
        # all cadastral geometry remain byte-for-byte unchanged on disk.
        for l in d['lots']:
            l['height'],l['asset_profile']=skyline_lot(l)
        d['districtLabels']=[*d['districtLabels'],['SKYLINE · SÜDWEST',-1080,1100]]
        self.skyline={'axis':'north-up: west X negative, south Z positive',
            'center':[-1080,1100],
            'maxHeight':max(l['height'] for l in d['lots']),
            'towers80m':sum(l['height']>=80 for l in d['lots']),
            'northMaxHeight':max(l['height'] for l in d['lots'] if l['z']<-500)}
        self.layout=d
        with gzip.open(HERE/'wc_world_v14.json.gz','rt') as f:original=json.load(f)
        self.assets=original['meta']
        self.details=detail_models()
        source={'house':[],'tower':[],'shop':[]}
        for i in self.details:
            a=self.assets[i]
            if a[1] in source and min(a[2:5])>0:source[a[1]].append(i)
        self.land={14:{},11:{}};self.roads={14:{},11:{}};self.houses={}
        self.triangles=triangulate(d['land'])
        for p in self.triangles:
            b=(min(v[0] for v in p),min(v[1] for v in p),max(v[0] for v in p),max(v[1] for v in p))
            for z in (14,11):
                for k in tiles_for(b,size_for(z)):self.land[z].setdefault(k,[]).append(p)
        self.segments=[]
        for r in d['roads']:
            pts=reduce_points(r['pts'])
            for a,b in zip(pts,pts[1:]):
                a=[*a,.04];b=[*b,.04];w=r['width'];record=(a,b,w,0)
                self.segments.append(record)
                for z in (14,11):
                    pad=w/2+2.6 if z==14 else 0
                    bounds=(min(a[0],b[0])-pad,min(a[1],b[1])-pad,max(a[0],b[0])+pad,max(a[1],b[1])+pad)
                    for k in tiles_for(bounds,size_for(z)):self.roads[z].setdefault(k,[]).append(record)
        self.courtyard_paths={}
        for path in d['courtyardPaths']:
            pts=path['pts'];pad=path['w']/2
            bounds=(min(v[0] for v in pts)-pad,min(v[1] for v in pts)-pad,max(v[0] for v in pts)+pad,max(v[1] for v in pts)+pad)
            for k in tiles_for(bounds,TILE):self.courtyard_paths.setdefault(k,[]).append(path)
        self.model_assignments=[]
        # New expansion lots use the identical logarithmic distance in a
        # precomputed source basis: only top eight are needed, not full sorts.
        source_basis={i:tuple(math.log(self.assets[i][j]) for j in (2,3,4)) for ids in source.values() for i in ids}
        for l in d['lots']:
            w,h,depth=l['w'],l['height'],l['d'];p=l['asset_profile']
            kind='tower' if h>15 else 'shop' if l['type']=='mission' or p in ('shop','warehouse','workshop','mixed-use','office','hotel') else 'house'
            # Closest real source proportions with deterministic variation among top 8.
            if l['id']<1260:
                rank=sorted(source[kind],key=lambda i:sum((math.log(q/self.assets[i][j]))**2 for q,j in [(w,2),(h,3),(depth,4)]))
            else:
                x0,y0,z0=math.log(w),math.log(h),math.log(depth)
                def score(i):
                    a,b,c=source_basis[i];return (x0-a)**2+(y0-b)**2+(z0-c)**2
                rank=heapq.nsmallest(8,source[kind],key=score)
            i=rank[(l['id']*17)%min(8,len(rank))]
            x,z,a=l['x'],l['z'],l['a'];self.model_assignments.append((l['id'],i))
            rx=(abs(math.cos(a))*w+abs(math.sin(a))*depth)/2;rz=(abs(math.sin(a))*w+abs(math.cos(a))*depth)/2
            for k in tiles_for((x-rx,z-rz,x+rx,z+rz),TILE):
                row=[i,x,z,a,w,h,depth,math.floor(x/TILE)==k[0] and math.floor(z/TILE)==k[1],False,l['id'],l['zone'],l['asset_profile']]
                if l.get('courtyard'):row.extend([l['door'],l['access'],True])
                self.houses.setdefault(k,[]).append(row)
        home=next(m for m in d['missions'] if m['type']=='home')
        self.spawn=home['access']
        wc_ext.install(self,d,original,triangulate,HERE)
    def meta(self):
        d=self.layout
        # Exact source coastlines and road centerlines for display only.
        # Avoid rasterizing triangulated land with gaps or loading 3D assets to view a map.
        overview={'land':[d['land']],
            'roads':[[a[0],a[1],b[0],b[1],w,kind] for a,b,w,kind in self.segments],
            'buildings':[[l[k] for k in ('x','z','a','w','d')] for l in d['lots']],
            'parks':d['newParks'],'courtyardPaths':d['courtyardPaths'],
            'labels':[['ALTSTADT',-94,0]]+d['districtLabels']}
        return {'overviewMap':overview,'assets':self.assets,'airport':self.airport,'airportTiles':self.airport_tiles,'spawn':self.spawn,'landmarks':{},'expansion':self.expansion_meta,'range':[-2048,1024,-1536,2048],'detailModels':self.details,
            'report':{'prototype':True,'buildings':len(self.layout['lots']),'roads':len(self.layout['roads']),
            'tileRoadSegments':len(self.segments),'landArea':round(abs(area(self.layout['land'])),2),'skyline':self.skyline},
            'reservedAreas':self.layout['reserves'],'missionLocationsPreviewOnly':self.layout['missions']}
    @functools.lru_cache(maxsize=24)
    def tile(self,z,x,y):
        if z not in (11,14) or abs(x)>8 or abs(y)>12:raise ValueError('outside preview')
        s=size_for(z);b=[x*s,y*s,(x+1)*s,(y+1)*s]
        land=[p for r in self.land[z].get((x,y),[]) if len(p:=clip_poly(r,b))>=3 and abs(area(p))>1e-5]
        land,render_land=wc_ext.tile_land(self,z,x,y,b,land)
        road_mask=[];roads=[]
        for a,q,w,kind in self.roads[z].get((x,y),[]):
            if z==14:road_mask.append([a,q,w,kind])
            line=clip_line(a,q,b)
            if line:roads.append([line[0],line[1],w,kind])
        return {'tx':x,'ty':y,'z':z,'bounds':b,'land':land,'renderLand':render_land,'accessPlazas':wc_ext.plazas_for(self,b),'facilityWalls':[], 'courtyardPaths':self.courtyard_paths.get((x,y),[]) if z==14 else [],'roads':roads,'roadMask':road_mask,'houses':self.houses.get((x,y),[]) if z==14 else []}
@functools.lru_cache(maxsize=1)
def world():return NewCityWorld()
def route(path):
    try:
        if path=='/api/wc-new-city/meta':return 200,world().meta(),'application/json; charset=utf-8'
        q=re.fullmatch(r'/api/wc-new-city/tile/(11|14)/(-?\d{1,2})/(-?\d{1,2})',path)
        if q:return 200,world().tile(*map(int,q.groups())),'application/json; charset=utf-8'
        if path.startswith(('/api/wc-new-city/airport/','/api/wc-new-city/landmark/harbor/')):
            raw=wc_ext.remapped_asset(path,world())
            return (200,raw,'application/octet-stream') if raw is not None else (404,{'error':'expansion asset not found'},'application/json')
        q=re.fullmatch(r'/api/wc-new-city/(detail|model)/(\d{1,3})',path)
        if q:
            raw=asset_blob(q[1],q[2])
            return (200,raw,'application/octet-stream') if raw is not None else (404,{'error':'asset not found'},'application/json')
    except (OSError,ValueError,KeyError):return 503,{'error':'new-city preview data unavailable'},'application/json'
    return 404,{'error':'not found'},'application/json'

"""Original-scale translated airport V4 and harbor geometry for new-city only.
Mesh partitions are preserved byte-for-byte; shifts are integral 512m tiles.
"""
from pathlib import Path
import math,json,re
from wc_world_data import TILE,size_for,tiles_for,asset_blob,pack_index,harbor_surface_cut,clip_poly
SOURCE_AIRPORT=(13461,10095,-math.pi/2)
AIR_SHIFT=(-24*TILE,-15*TILE)
HARBOR_SHIFT=(-35*TILE,4*TILE)
AIR_CENTER=(SOURCE_AIRPORT[0]+AIR_SHIFT[0],SOURCE_AIRPORT[1]+AIR_SHIFT[1])
SOURCE_HARBOR=(18600.,-2133.33)
HARBOR_CENTER=(SOURCE_HARBOR[0]+HARBOR_SHIFT[0],SOURCE_HARBOR[1]+HARBOR_SHIFT[1])
AIR_BOUNDS=(AIR_CENTER[0]-780,AIR_CENTER[1]-1900,AIR_CENTER[0]+780,AIR_CENTER[1]+1900)
# Airport footprint corners are fully inside this surrounding coastal land apron.
AIR_ISLAND=[(350,480),(630,460),(1570,460),(2000,485),(2030,700),(2030,4090),(1990,4390),(1700,4430),(690,4430),(350,4400),(330,4100),(330,710)]
# Port islet follows original 620x400m oval. East-facing navigation opening remains open to sea.
HX,HZ=HARBOR_CENTER
HARBOR_ISLAND=[(HX+326*math.cos(2*math.pi*i/96),HZ+216*math.sin(2*math.pi*i/96)) for i in range(3,94)]
HARBOR_ISLAND += [(HX+292,HZ-42),(HX+292,HZ+42)]
# connecting roads begin at actual existing gate nodes (validated by install).
AIR_PATH=[(38,314.5,.04),(87,314.5,.04),(87,370,.04),(160,420,.16),(1010,420,.16),(1138,470,.13),(1138,525,.13)]
HARBOR_PATH=[(153,114,.04),(185,114,.04),(260,114,.18),(350,-85.33,.27),(370,-85.33,.39)]
def subdivide(a,b,w,kind,length=18):
    n=max(1,math.ceil(math.hypot(b[0]-a[0],b[1]-a[1])/length))
    at=lambda i:[round(a[k]+(b[k]-a[k])*i/n,3) for k in range(3)]
    return [(at(i),at(i+1),w,kind) for i in range(n)]
def rounded_path(path):
    out=[path[0]]
    for a,b,c in zip(path,path[1:],path[2:]):
        da=math.dist(a[:2],b[:2]);dc=math.dist(b[:2],c[:2]);r=min(7.,da*.25,dc*.25)
        left=tuple(b[i]+(a[i]-b[i])*r/da for i in range(3));right=tuple(b[i]+(c[i]-b[i])*r/dc for i in range(3))
        out.append(left)
        for k in range(1,9):
            t=k/8;out.append(tuple((1-t)**2*left[i]+2*(1-t)*t*b[i]+t*t*right[i] for i in range(3)))
    out.append(path[-1]);return out
def strip(a,b,w):
    dx,dz=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dz);ux,uz=dx/L,dz/L;nx,nz=-uz,ux;r=w/2
    return [[a[0]-ux*.25+nx*r,a[1]-uz*.25+nz*r],[a[0]-ux*.25-nx*r,a[1]-uz*.25-nz*r],[b[0]+ux*.25-nx*r,b[1]+uz*.25-nz*r],[b[0]+ux*.25+nx*r,b[1]+uz*.25+nz*r]]
def bounds(p):return (min(q[0] for q in p),min(q[1] for q in p),max(q[0] for q in p),max(q[1] for q in p))
def area(p):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))/2)
def insert_poly(table,p):
    box=bounds(p)
    for z in (14,11):
        for k in tiles_for(box,size_for(z)):table[z].setdefault(k,[]).append(p)
def insert_road(world,r):
    a,b,w,kind=r;world.segments.append(r)
    for z in (14,11):
        pad=w/2+2.6 if z==14 else 0
        box=(min(a[0],b[0])-pad,min(a[1],b[1])-pad,max(a[0],b[0])+pad,max(a[1],b[1])+pad)
        for k in tiles_for(box,size_for(z)):world.roads[z].setdefault(k,[]).append(r)
def make_meta(here):
    old=json.loads((Path(here)/'wc_landmarks.json').read_text())['harbor']
    sx,sz=HARBOR_SHIFT[0]//TILE,HARBOR_SHIFT[1]//TILE
    harbor={**old,'center':list(HARBOR_CENTER),'tiles':[[x+sx,z+sz] for x,z in old['tiles']],
      'bounds':[old['bounds'][i]+HARBOR_SHIFT[i%2] for i in range(4)],
      'translatedFrom':old['center'],'sourceScale':1}
    airport_tiles=[]
    for f in sorted(Path(here).glob('wc_airport_v4_*.pack')):
        _,idx=pack_index(f)
        airport_tiles.extend([[int(x)+AIR_SHIFT[0]//TILE,int(z)+AIR_SHIFT[1]//TILE] for x,z in (k.split('/') for k in idx)])
    return harbor,sorted(airport_tiles)
def install(world,layout,source,triangulate,here):
    """Populate ONLY extra tile records. source is loaded original V14 JSON."""
    if layout.get('airportDisabled') and layout.get('harborDisabled'):
        gates={v['name']:v['access']['point'] for v in layout['reserves']}
        world.expansion_land={14:{},11:{}};world.expansion_bridge={14:{},11:{}}
        world.airport=None;world.airport_tiles=[];world.harbor=None
        world.access_plazas=[
            {'name':'Südplatz','bounds':[39,293,129,349],'gate':gates['Südplatz'],'function':'Öffentlicher Stadtplatz'},
            {'name':'Ostplatz','bounds':[154,80,176,154],'gate':gates['Ostplatz'],'function':'Öffentlicher Küstenplatz'}
        ]
        world.expansion_meta={'sourceScale':1,'accessPlazas':world.access_plazas,'parks':layout['newParks'],'roadSegments':0}
        return
    if layout.get('airportDisabled'):
        install_harbor_only(world,layout,triangulate,here)
        return
    gates={v['name']:v['access']['point'] for v in layout['reserves']}
    assert tuple(gates['Airport'])==AIR_PATH[0][:2] and tuple(gates['Harbor'])==HARBOR_PATH[0][:2]
    world.expansion_land={14:{},11:{}} # actual island land
    world.expansion_bridge={14:{},11:{}} # walkable decks, omitted from terrain renderer
    for polygon in (AIR_ISLAND,HARBOR_ISLAND):
        for tri in triangulate(polygon):insert_poly(world.expansion_land,tri)
    start=len(world.segments)
    for path,width,land_segments in [(AIR_PATH,10,1),(HARBOR_PATH,8,1)]:
        chain=rounded_path(path)
        for i,(a,b) in enumerate(zip(chain,chain[1:])):
            kind=0 if i<land_segments else 1
            rlist=subdivide(a,b,width,kind)
            for r in rlist:
                insert_road(world,r)
                if kind==1:insert_poly(world.expansion_bridge,strip(r[0],r[1],width+.35))
    airport_roads=[]
    for x,z,y,X,Z,Y,w,kind in source['roads']:
        if kind!=2:continue
        a=[x/100+AIR_SHIFT[0],z/100+AIR_SHIFT[1],y/100];b=[X/100+AIR_SHIFT[0],Z/100+AIR_SHIFT[1],Y/100]
        airport_roads.append((a,b,w/100,2));insert_road(world,(a,b,w/100,2))
    assert len(airport_roads)==3 and airport_roads[0][0]==list(AIR_PATH[-1]) # exact gate join
    world.airport=[*AIR_CENTER,SOURCE_AIRPORT[2]]
    world.harbor,world.airport_tiles=make_meta(here)
    world.access_plazas=[
      {'name':'Airport Transferplatz','bounds':[39,293,129,349],'gate':list(AIR_PATH[0][:2]),'function':'Transit plaza and airport access road, not terminal'},
      {'name':'Hafen Transferplatz','bounds':[154,80,176,154],'gate':list(HARBOR_PATH[0][:2]),'function':'Public harbor access plaza, not full harbor'}
    ]
    world.expansion_meta={'sourceScale':1,'accessPlazas':world.access_plazas,'airportSourceBounds':list(AIR_BOUNDS),'airportTiles':world.airport_tiles,
        'airportSourceShift':list(AIR_SHIFT),'harborSourceShift':list(HARBOR_SHIFT),
        'airportLand':AIR_ISLAND,'harborLand':HARBOR_ISLAND,
        'airportApproach':AIR_PATH,'harborApproach':HARBOR_PATH,
        'roadSegments':len(world.segments)-start,
        'facilityCollision':'Road height and water masks retained. Original V4/HARBOR packs contain triangles, not semantic building colliders; entering buildings or driving on terminal roofs is not validated.'}
def install_harbor_only(world,layout,triangulate,here):
    gates={v['name']:v['access']['point'] for v in layout['reserves']}
    assert tuple(gates['Harbor'])==HARBOR_PATH[0][:2]
    world.expansion_land={14:{},11:{}};world.expansion_bridge={14:{},11:{}}
    for tri in triangulate(HARBOR_ISLAND):insert_poly(world.expansion_land,tri)
    start=len(world.segments)
    chain=rounded_path(HARBOR_PATH)
    # First part of this approach lies on the enlarged coast; preserve the
    # actual deck wherever it still crosses water, no new road into the sea.
    for i,(a,b) in enumerate(zip(chain,chain[1:])):
        kind=0 if i==0 else 1
        for r in subdivide(a,b,8,kind):
            insert_road(world,r)
            if kind==1:insert_poly(world.expansion_bridge,strip(r[0],r[1],8.35))
    world.airport=None;world.airport_tiles=[]
    old=json.loads((Path(here)/'wc_landmarks.json').read_text())['harbor']
    sx,sz=HARBOR_SHIFT[0]//TILE,HARBOR_SHIFT[1]//TILE
    world.harbor={**old,'center':list(HARBOR_CENTER),'tiles':[[x+sx,z+sz] for x,z in old['tiles']],
      'bounds':[old['bounds'][i]+HARBOR_SHIFT[i%2] for i in range(4)],'translatedFrom':old['center'],'sourceScale':1}
    world.access_plazas=[
      {'name':'Südplatz','bounds':[39,293,129,349],'gate':list(gates['Südplatz']),'function':'Öffentlicher Stadtplatz'},
      {'name':'Hafen Transferplatz','bounds':[154,80,176,154],'gate':list(HARBOR_PATH[0][:2]),'function':'Public harbor access plaza'}
    ]
    world.expansion_meta={'sourceScale':1,'accessPlazas':world.access_plazas,
        'parks':layout['newParks'],'harborSourceShift':list(HARBOR_SHIFT),'harborLand':HARBOR_ISLAND,
        'harborApproach':HARBOR_PATH,'roadSegments':len(world.segments)-start}
def active_walls(world,rows):
    if world.layout.get('harborDisabled'):return []
    if not world.layout.get('airportDisabled'):return rows
    # The unchanged source wall pack contains 2 facilities. In the new map
    # retain exactly Harbor's slices, exclude all invisible old Airport walls.
    a,b,c,d=world.harbor['bounds']
    return [r for r in rows if min(r[0],r[2])>=a-.5 and max(r[0],r[2])<=c+.5 and min(r[1],r[3])>=b-.5 and max(r[1],r[3])<=d+.5]
def clipped(table,z,x,y,b):
    return [p for r in table[z].get((x,y),[]) if len(p:=clip_poly(r,b))>=3 and area(p)>1e-5]
def airport_cut(land):
    # Remove terrain inside exact original model rectangle to avoid grass hiding model/z-fighting.
    x0,z0,x1,z1=AIR_BOUNDS;out=[]
    for p in land:
        for b in [(-1e8,-1e8,x0,1e8),(x1,-1e8,1e8,1e8),(x0,-1e8,x1,z0),(x0,z1,x1,1e8)]:
            if len(q:=clip_poly(p,b))>=3 and area(q)>1e-5:out.append(q)
    return out
def tile_land(world,z,x,y,b,core):
    islands=clipped(world.expansion_land,z,x,y,b)
    bridge=clipped(world.expansion_bridge,z,x,y,b)
    render=core+islands if world.layout.get('harborDisabled') else harbor_surface_cut(core+islands if world.layout.get('airportDisabled') else airport_cut(core+islands),b,HARBOR_CENTER)
    return core+islands+bridge,render
def remapped_asset(path,world):
    q=re.fullmatch(r'/api/wc-new-city/airport/(-?\d{1,2})/(-?\d{1,2})',path)
    if q:
        x,z=map(int,q.groups())
        if [x,z] not in world.airport_tiles:return None
        return asset_blob('airport',f'{x-AIR_SHIFT[0]//TILE}/{z-AIR_SHIFT[1]//TILE}')
    q=re.fullmatch(r'/api/wc-new-city/landmark/harbor/(-?\d{1,2})/(-?\d{1,2})',path)
    if q:
        x,z=map(int,q.groups())
        if not world.harbor or [x,z] not in world.harbor['tiles']:return None
        return asset_blob('landmark',f'harbor/{x-HARBOR_SHIFT[0]//TILE}/{z-HARBOR_SHIFT[1]//TILE}')
    return None

def plazas_for(world,b):
    out=[]
    for p in world.access_plazas:
        x0,z0,x1,z1=p['bounds']
        ring=[[x0,z0],[x1,z0],[x1,z1],[x0,z1]]
        q=clip_poly(ring,b)
        if len(q)>=3 and area(q)>1e-5:out.append(q)
    return out

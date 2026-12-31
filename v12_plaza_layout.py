"""Build small accessible plazas and street furniture in verified vacant frontage land.
Uses original terrain faces, actual paving, all nearby building footprints and tree exclusion.
No original model or placement is changed. Output is a separate optional layer.
"""
import argparse, collections, json, math
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from v12_source_geometry import glb, load_mainland, write_glb
def surfaces(path):
    doc,b=glb(path);o=doc['nodes'][0]['translation'];parts={}
    for p in doc['meshes'][0]['primitives']:
        name=doc['materials'][p['material']]['name'];a=doc['accessors'][p['attributes']['POSITION']];v=doc['bufferViews'][a['bufferView']];parts[name]=np.frombuffer(b,dtype='<f4',count=a['count']*3,offset=v.get('byteOffset',0)).reshape(-1,3,3).astype(float)
    return o,parts

SIZE=512

def footprint(row,asset):
    c=math.cos(row[6]);sn=math.sin(row[6]);w=asset['width']/2+.25;d=asset['depth']/2+.25
    return s.Polygon([[row[3]+c*x+sn*z,row[5]-sn*x+c*z] for x,z in [(-w,-d),(w,-d),(w,d),(-w,d)]])

def build(root,mapfile,out):
    out.mkdir(parents=True,exist_ok=True)
    roadsfile=root/'traffic-roads.json'
    if (root/'stage7b/local-roads.json').exists():roadsfile=root/'stage7b/local-roads.json'
    roads=json.loads(roadsfile.read_text())['roads']
    manifest=json.loads((root/'paving/manifest.json').read_text());tiles={tuple(f['origin'][::2]):f for f in manifest['files']}
    area=s.union_all([s.box(x,z,x+SIZE,z+SIZE) for x,z in tiles]);near=s.buffer(area,45)
    cat=json.loads((root/'frontage/catalog.json').read_text());bm=json.loads((root/'frontage/manifest.json').read_text());buildings=[]
    for f in bm['files']:
        x,_,z=f['origin']
        if near.intersects(s.box(x,z,x+SIZE,z+SIZE)):
            buildings.extend(footprint(r,cat[r[0]]) for r in json.loads((root/'frontage'/f['file']).read_text()))
    building=STRtree(buildings)
    tm=json.loads((root/'trees/placements/manifest.json').read_text());trees=[]
    for f in tm['files']:
        x,_,z=f['origin']
        if near.intersects(s.box(x,z,x+SIZE,z+SIZE)):
            trees.extend(s.Point(r[1],r[3]).buffer(tm['maxRadius']+.15) for r in json.loads((root/'trees/placements'/f['file']).read_text()))
    tree=STRtree(trees)
    road_shapes=[];walk_shapes=[];walk_tri=[]
    for f in manifest['files']:
        o,ps=surfaces(root/'paving'/f['file'])
        for k in ('Asphalt','Gehweg'):
            if k not in ps:continue
            p=s.polygons(ps[k][:,:,[0,2]]+np.asarray(o)[[0,2]])
            road_shapes.extend(p)
            if k=='Gehweg':walk_shapes.extend(p);walk_tri.extend(ps[k]+np.asarray(o))
    road=STRtree(road_shapes);walk=STRtree(walk_shapes);walk_tri=np.asarray(walk_tri);walk_n=np.cross(walk_tri[:,1]-walk_tri[:,0],walk_tri[:,2]-walk_tri[:,0])
    def walk_height(p):
        ids=walk.query(s.Point(*p),predicate='intersects')
        if not len(ids):return None
        a=walk_tri[ids,0];nn=walk_n[ids];return float(np.max(a[:,1]-(nn[:,0]*(p[0]-a[:,0])+nn[:,2]*(p[1]-a[:,2]))/nn[:,1]))
    v,f=load_mainland(mapfile);tri=v[f];xz=tri[:,:,[0,2]];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);valid=np.abs(n[:,1])>1e-8;tri=tri[valid];n=n[valid];terrain=s.polygons(xz[valid]);ground_tree=STRtree(terrain)
    def height(p):
        ids=ground_tree.query(s.Point(*p),predicate='intersects')
        if not len(ids):return None
        t=tri[ids,0];nn=n[ids];return float(np.max(t[:,1]-(nn[:,0]*(p[0]-t[:,0])+nn[:,2]*(p[1]-t[:,2]))/nn[:,1]))
    def terrain_patch(poly):
        ids=ground_tree.query(poly,predicate='intersects');parts,ii=s.get_parts(s.intersection(terrain[ids],poly),return_index=True);keep=(s.get_type_id(parts)==3)&(s.area(parts)>1e-8);parts=parts[keep];ii=ii[keep];tt,j=s.get_parts(s.constrained_delaunay_triangles(parts),return_index=True);keep=s.area(tt)>1e-8;tt=tt[keep];j=j[keep]
        if not len(tt):return None
        q=s.get_coordinates(tt).reshape(-1,4,2)[:,:3];src=tri[ids[ii[j]],0];nn=n[ids[ii[j]]];y=src[:,1,None]-(nn[:,0,None]*(q[:,:,0]-src[:,0,None])+nn[:,2,None]*(q[:,:,1]-src[:,2,None]))/nn[:,1,None];t=np.stack([q[:,:,0],y+.035,q[:,:,1]],axis=2);assert abs(float(s.area(tt).sum())-poly.area)<1e-4;flip=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1]<0;t[flip]=t[flip][:,[0,2,1]];return t
    groups=collections.defaultdict(list);occupied=[];rejected=collections.Counter();sites=[]
    # Near-edge access remains open at the sidewalk; select only clear, contiguous land.
    for r in sorted(roads,key=lambda r:r['id']):
        a=np.array(r['points'][0][::2]);b=np.array(r['points'][-1][::2]);d=b-a;L=np.linalg.norm(d)
        if L<30:continue
        d/=L;right=np.array([-d[1],d[0]]);half=r['width']/2+r['sidewalk'];
        for side in (-1,1):
            zaxis=right*side
            for at in np.arange(13,L-13,24):
                front=a+d*at+zaxis*(half+.07)
                for width,depth in [(14.,9.),(10.,6.)]:
                    center=front+zaxis*depth/2;poly=s.Polygon([center+d*u+zaxis*w for u,w in [(-width/2,-depth/2),(width/2,-depth/2),(width/2,depth/2),(-width/2,depth/2)]]);key=tuple((np.floor(center/SIZE)*SIZE).astype(int))
                    if key not in tiles or not s.box(key[0]+.1,key[1]+.1,key[0]+SIZE-.1,key[1]+SIZE-.1).covers(poly):rejected['tile']+=1;continue
                    if len(road.query(poly,predicate='intersects')) or len(building.query(s.buffer(poly,.12),predicate='intersects')) or len(tree.query(poly,predicate='intersects')) or any(p.distance(poly)<1.2 for p in occupied):rejected['occupied']+=1;continue
                    # The complete width of the entrance must approach actual sidewalk triangles.
                    edge=s.LineString([front-d*1.1,front+d*1.1]);hits=walk.query(edge.buffer(.22),predicate='intersects')
                    if not len(hits) or s.intersection(s.union_all([walk_shapes[i] for i in hits]),edge.buffer(.22)).area<.15:rejected['access']+=1;continue
                    heights=[(walk_height(front+d*u-zaxis*.13),height(front+d*u)) for u in (-.8,0,.8)]
                    if any(a0 is None or b0 is None or abs(a0-b0-.035)>.25 for a0,b0 in heights):rejected['accessHeight']+=1;continue
                    patch=terrain_patch(poly)
                    if patch is None or np.ptp(patch[:,:,1])>1.0 or patch[:,:,1].min()<.3:rejected['grade']+=1;continue
                    # Preserve a 2.2m clear central aisle; furniture resides on the sides.
                    o=[int(key[0]),0,int(key[1])];local=[];colliders=[]
                    def world(u,w):return center+d*u+zaxis*w
                    def box(u,w,y,sx,sy,sz,col,name):
                        p=np.array([[*world(u+i*sx/2,w+k*sz/2)] for i,k in [(-1,-1),(1,-1),(1,1),(-1,1)]]);base=np.c_[p[:,0],np.full(4,y),p[:,1]];vv=np.concatenate([base,base+[0,sy,0]]);faces=np.array([[0,1,2],[0,2,3],[4,6,5],[4,7,6],[0,4,5],[0,5,1],[1,5,6],[1,6,2],[2,6,7],[2,7,3],[3,7,4],[3,4,0]]);local.append((name,col,vv[faces if side==1 else faces[:,[0,2,1]]]))
                    def obstacle(u,w,sx,sz):
                        p=world(u,w);colliders.append([float(p[0]),float(p[1]),float(sx),float(sz),math.atan2(-d[1],d[0])])
                    def bench(u,w):
                        p=world(u,w);y=max(height(world(u+x,w+z)) for x in (-.85,.85) for z in (-.32,.32))+.035
                        for x in (-.64,.64):
                            base=min(height(world(u+x+dx,w+dz)) for dx in (-.05,.05) for dz in (-.22,.22))+.025
                            box(u+x,w,base,.09,y+.43-base,.42,(.22,.25,.25),'Steel');box(u+x,w+.19,base,.07,y+.87-base,.07,(.22,.25,.25),'Steel')
                        for k in range(5):box(u,w-.19+k*.095,y+.43,1.65,.065,.08,(.39,.24,.13),'Wood')
                        for k in range(3):box(u,w+.21,y+.57+k*.10,1.65,.08,.055,(.39,.24,.13),'Wood')
                        obstacle(u,w,1.75,.65)
                    def tube(u,w,y,r0,r1,h,col,name,segments=12):
                        p=world(u,w);a=np.arange(segments)*2*np.pi/segments;lo=np.c_[p[0]+r0*np.cos(a),np.full(segments,y),p[1]+r0*np.sin(a)];hi=np.c_[p[0]+r1*np.cos(a),np.full(segments,y+h),p[1]+r1*np.sin(a)];tris=[]
                        for k in range(segments):
                            j=(k+1)%segments;tris.extend([[lo[k],hi[k],hi[j]],[lo[k],hi[j],lo[j]],[[p[0],y+h,p[1]],hi[j],hi[k]]])
                        local.append((name,col,np.asarray(tris)))
                    def petal(u,w,y,a,length,width,col,name):
                        p=world(u,w);dr=d*math.cos(a)+zaxis*math.sin(a);sr=-d*math.sin(a)+zaxis*math.cos(a);q=p+dr*length;mid=p+dr*length*.55;v=np.array([[p[0],y,p[1]],[mid[0]+sr[0]*width,y+.025,mid[1]+sr[1]*width],[q[0],y+.035,q[1]],[mid[0]-sr[0]*width,y+.025,mid[1]-sr[1]*width]]);t=v[[[0,1,2],[0,2,3],[2,1,0],[3,2,0]]];local.append((name,col,t))
                    def planter(u,w):
                        y=max(height(world(u+x,w+z)) for x in (-.675,.675) for z in (-.41,.41))+.035;base=min(height(world(u+x,w+z)) for x in (-.675,.675) for z in (-.41,.41))+.025;box(u,w,base,1.35,y+.32-base,.82,(.48,.46,.42),'Stone');box(u,w,y+.32,1.20,.04,.68,(.17,.105,.06),'Soil')
                        for i in range(7):
                            x=u-.48+i*.16;z=w+.06*math.sin(i*2.7+r['id']);h=.16+.045*(i%3);tube(x,z,y+.36,.011,.008,h,(.19,.33,.105),'Stems',6)
                            for a in (i*2.4,i*2.4+math.pi):petal(x,z,y+.42,a,.11,.035,(.23,.39,.11),'Leaves')
                            col=[(.80,.36,.19),(.72,.58,.21),(.68,.24,.31)][(r['id']+i)%3]
                            for k in range(5):petal(x,z,y+.36+h,k*2*math.pi/5+i,.068,.025,col,'Petals')
                            tube(x,z,y+.36+h,.018,.014,.025,(.79,.58,.16),'FlowerCenters',8)
                        obstacle(u,w,1.40,.90)
                    def lamp(u,w):
                        p=world(u,w);y=max(height(world(u+x,w+z)) for x in (-.19,.19) for z in (-.19,.19))+.035;base=min(height(world(u+x,w+z)) for x in (-.19,.19) for z in (-.19,.19))+.025
                        tube(u,w,base,.17,.13,y+.10-base,(.28,.30,.29),'Steel');tube(u,w,y+.10,.062,.047,3.04,(.25,.28,.29),'Steel');tube(u,w,y+3.14,.055,.18,.18,(.24,.27,.28),'Steel');tube(u,w,y+3.32,.18,.16,.13,(.84,.77,.57),'LampLens');tube(u,w,y+3.45,.19,.09,.07,(.20,.23,.24),'Steel');obstacle(u,w,.38,.38)
                    def bin(u,w):
                        p=world(u,w);y=max(height(world(u+x,w+z)) for x in (-.2,.2) for z in (-.2,.2))+.035;base=min(height(world(u+x,w+z)) for x in (-.2,.2) for z in (-.2,.2))+.025;box(u,w,base,.40,y+.73-base,.40,(.22,.26,.23),'Steel');box(u,w,y+.73,.45,.055,.45,(.14,.16,.15),'Steel');obstacle(u,w,.5,.5)
                    for u in (-width*.30,width*.30):bench(u,depth*.24);planter(u,-depth*.20)
                    bin(width*.40,depth*.37);lamp(-width*.40,depth*.37)
                    groups[key].append((patch,local,colliders,dict(road=r['id'],polygon=s.get_coordinates(poly).tolist(),center=center.tolist(),area=poly.area,benches=2,planters=2,bins=1,lamps=1)))
                    occupied.append(poly);sites.append(poly);break
    files=[];totals=collections.Counter()
    for key,rows in sorted(groups.items()):
        o=[int(key[0]),0,int(key[1])];parts=collections.defaultdict(list);surface=[];colliders=[];records=[]
        for p,items,c,record in rows:
            surface.append(p-np.asarray(o));colliders.extend(c);records.append(record)
            for name,col,tt in items:parts[(name,col)].append(tt-np.asarray(o))
        ident=f'{key[0]//SIZE}-{key[1]//SIZE}';sf=f'plaza-surface-{ident}.glb';ff=f'plaza-furniture-{ident}.glb';write_glb(out/sf,[('PlazaPavers',(.56,.54,.49),np.concatenate(surface))],o);write_glb(out/ff,[(name,col,np.concatenate(t)) for (name,col),t in parts.items()],o)
        files.append(dict(origin=o,key=f'{key[0]//SIZE},{key[1]//SIZE}',surface=sf,furniture=ff,sites=records,colliders=colliders));totals.update({'sites':len(rows),'benches':2*len(rows),'planters':2*len(rows),'bins':len(rows),'lamps':len(rows),'areaM2':sum(q['area'] for q in records)})
    # independent accepted geometry checks, including all site pairs.
    pairs=STRtree(sites).query(sites,predicate='intersects') if sites else np.empty((2,0),int);assert np.all(pairs[0]==pairs[1]);assert not len(building.query(sites,predicate='intersects')[0]);assert not len(road.query(sites,predicate='intersects')[0]);assert not len(tree.query(sites,predicate='intersects')[0]);
    report=dict(tileSize=SIZE,**dict(totals),tiles=len(files),rejected=dict(rejected),files=files);(out/'manifest.json').write_text(json.dumps(report,separators=(',',':')));print({k:v for k,v in report.items() if k!='files'},flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('map',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.root,a.map,a.out)

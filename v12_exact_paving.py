"""Create pavement clipped against actual terrain faces, with provable vertex clearance.
Python 3 + shapely>=2.1, numpy, scipy. Run separate aligned regions to resume.
"""
import argparse,json,math,time
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from scipy.spatial import cKDTree
from v12_source_geometry import write_glb,load_mainland

def road_profile(roads):
    p0=np.concatenate([np.asarray(r['points'],float)[:-1] for r in roads]);p1=np.concatenate([np.asarray(r['points'],float)[1:] for r in roads]);d=p1-p0;dd=np.sum(d[:,::2]**2,axis=1);mid=(p0[:,::2]+p1[:,::2])/2;kd=cKDTree(mid);half=float(np.sqrt(dd.max())/2)
    def height(xz):
        xz=np.asarray(xz);dist,ids=kd.query(xz,k=min(8,len(mid)));ids=ids.reshape(len(xz),-1);dist=dist.reshape(ids.shape);diff=xz[:,None,:]-p0[ids][:,:,::2];v=d[ids][:,:,::2];t=np.clip(np.sum(diff*v,axis=2)/dd[ids],0,1);err=np.sum((diff-v*t[:,:,None])**2,axis=2);k=err.argmin(1);row=np.arange(len(xz));best=ids[row,k];bt=t[row,k]
        for j in np.flatnonzero(dist[:,-1]<=np.sqrt(err[row,k])+half+1e-7):
            c=np.sort(kd.query_ball_point(xz[j],float(np.sqrt(err[j,k[j]])+half+1e-7)));diff=xz[j]-p0[c,::2];v=d[c,::2];tt=np.clip(np.sum(diff*v,axis=1)/dd[c],0,1);q=np.sum((diff-v*tt[:,None])**2,axis=1);chosen=np.flatnonzero(q<=q.min()+1e-10)[0];best[j]=c[chosen];bt[j]=tt[chosen]
        return p0[best,1]+bt*d[best,1]
    return height

def create(roads,mapfile,output,region,tile=512):
    output.mkdir(parents=True,exist_ok=True);start=time.time();vertices,faces=load_mainland(mapfile);tri=vertices[faces];xz=tri[:,:,[0,2]];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);valid=np.abs(cross[:,1])>1e-8;tri=tri[valid];xz=xz[valid];cross=cross[valid];terrain=s.polygons(xz);ttree=STRtree(terrain);height=road_profile(roads)
    lines=s.linestrings(np.array([[r['points'][0][::2],r['points'][-1][::2]] for r in roads]));w=np.array([r['width']/2 for r in roads]);sw=np.array([r['sidewalk'] for r in roads]);asphalt=s.buffer(lines,w,quad_segs=6);outer=s.buffer(lines,w+sw,quad_segs=6);rtree=STRtree(outer)
    def ground(p,ids):
        a=tri[ids,0];n=cross[ids];return a[:,1]-(n[:,0]*(p[:,0]-a[:,0])+n[:,2]*(p[:,1]-a[:,2]))/n[:,1]
    def lift(p,ids,offset):
        g=ground(p,ids);return np.maximum(height(p),g+.025)+offset,g
    def pieces(shape,ids,kind):
        if shape.is_empty:return np.array([],object),np.array([],int)
        pp=s.intersection(terrain[ids],shape);p,i=s.get_parts(pp,return_index=True);keep=s.get_type_id(p)==kind;p=p[keep];i=i[keep];return p,ids[i]
    def mesh(shape,ids,origin,offset):
        p,own=pieces(shape,ids,3)
        if not len(p):return np.empty((0,3,3)),0.,0.,0.
        t,j=s.get_parts(s.constrained_delaunay_triangles(s.segmentize(p,8)),return_index=True);keep=s.area(t)>1e-7;t=t[keep];j=j[keep];a=s.get_coordinates(t).reshape(-1,4,2)[:,:3];own=np.repeat(own[j],3);flat=a.reshape(-1,2);y,g=lift(flat,own,offset);v=np.stack([flat[:,0]-origin[0],y,flat[:,1]-origin[2]],axis=1).reshape(-1,3,3);v=v.astype('f4');n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);keep=np.abs(n[:,1])>1e-8;v=v[keep];n=n[keep];rev=n[:,1]<0;v[rev]=v[rev][:,[0,2,1]];clearance=float((y-g).min());assert clearance>=.024+offset
        slope=float(np.max(np.hypot(n[:,0],n[:,2])/np.abs(n[:,1]))) if len(n) else 0.
        return v,float(s.area(t).sum()),clearance,slope
    def curbs(shape,ids,origin):
        p,own=pieces(shape,ids,1);out=[]
        if not len(p):return np.empty((0,3,3))
        # Segmentized line pieces split exactly at source terrain edges.
        p=s.segmentize(p,8);coords,idx=s.get_coordinates(p,return_index=True);same=idx[1:]==idx[:-1];left=coords[:-1][same];right=coords[1:][same];f=own[idx[:-1][same]];keep=np.linalg.norm(right-left,axis=1)>1e-6;left=left[keep];right=right[keep];f=f[keep];yl,_=lift(left,f,.02);yr,_=lift(right,f,.02);a=np.c_[left[:,0]-origin[0],yl,left[:,1]-origin[2]];b=np.c_[right[:,0]-origin[0],yr,right[:,1]-origin[2]];u=a+[0,.16,0];v=b+[0,.16,0];return np.concatenate([np.stack([a,b,u],axis=1),np.stack([b,v,u],axis=1)])
    totals={'tiles':0,'asphaltTriangles':0,'pavingTriangles':0,'curbTriangles':0,'minVertexClearance':float('inf'),'maxAsphaltTriangleSlope':0.,'uncoveredAreaM2':0.,'asphaltPavingOverlapM2':0.};manifest=[];x0,z0,x1,z1=region
    for x in range(math.floor(x0/tile),math.ceil(x1/tile)):
      for z in range(math.floor(z0/tile),math.ceil(z1/tile)):
        clip=s.box(max(x*tile,x0),max(z*tile,z0),min((x+1)*tile,x1),min((z+1)*tile,z1));rs=rtree.query(clip,predicate='intersects')
        if not len(rs):continue
        if (output/f'paving-{x}-{z}.glb').exists():continue
        ids=ttree.query(clip,predicate='intersects');road=s.intersection(s.union_all(asphalt[rs]),clip);total=s.intersection(s.union_all(outer[rs]),clip);pav=s.difference(total,road);o=[x*tile,0,z*tile];a,aa,ca,sa=mesh(road,ids,o,.02);b,ba,cb,sb=mesh(pav,ids,o,.18);c=curbs(s.intersection(road.boundary,pav.boundary),ids,o)
        if not len(a) and not len(b):continue
        uncovered=max(0.,total.area-aa-ba);overlap=road.intersection(pav).area;name=f'paving-{x}-{z}.glb';write_glb(output/name,[('Asphalt',(.105,.115,.12),a),('Gehweg',(.55,.52,.47),b),('Bordstein',(.43,.42,.39),c)],o);manifest.append(dict(file=name,origin=o,asphalt=len(a),paving=len(b),curb=len(c),uncoveredAreaM2=round(uncovered,6)));totals['tiles']+=1;totals['asphaltTriangles']+=len(a);totals['pavingTriangles']+=len(b);totals['curbTriangles']+=len(c);totals['minVertexClearance']=min(totals['minVertexClearance'],*[q for q in (ca,cb) if q>0]);totals['maxAsphaltTriangleSlope']=max(totals['maxAsphaltTriangleSlope'],sa);totals['uncoveredAreaM2']+=uncovered;totals['asphaltPavingOverlapM2']+=overlap
    totals['elapsed']=round(time.time()-start,2);result=dict(region=region,tileSize=tile,**totals,method='Road and sidewalk triangles clipped to original terrain faces; linear clearance proof before float32 conversion.',limitations=['Triangle slopes still need road-grade and seam review','No lane markings, curb ramps or traffic logic','No live gameplay test'],files=manifest);(output/f'region-{int(x0)}-{int(z0)}-{int(x1)}-{int(z1)}.json').write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k!='files'},flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('roads');p.add_argument('map');p.add_argument('output',type=Path);p.add_argument('--region',nargs=4,type=float,required=True);p.add_argument('--tile',type=int,default=512);a=p.parse_args();create(json.loads(Path(a.roads).read_text())['roads'],a.map,a.output,a.region,a.tile)

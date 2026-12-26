"""Fill gaps between audited original building placements in resumable road batches."""
import argparse,json,math,collections,time
from pathlib import Path
import numpy as np
import shapely as s
from shapely import STRtree
from v12_source_geometry import glb,terrain

U=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])
def footprints(rows,cat,margin=.25):
    p=np.asarray(rows,float);d=np.array([[a['width'],a['depth']] for a in cat])[p[:,0].astype(int)]/2+margin;v=U[None,:,:]*d[:,None,:];c=np.cos(p[:,6]);sn=np.sin(p[:,6]);x=p[:,3,None]+v[:,:,0]*c[:,None]+v[:,:,1]*sn[:,None];z=p[:,5,None]-v[:,:,0]*sn[:,None]+v[:,:,1]*c[:,None];return s.polygons(np.stack([x,z],2))

def main(root,mapfile,out,batch_size,limit):
    out.mkdir(parents=True,exist_ok=True);cat=json.loads((root/'v12-asset-catalog.json').read_text());base=json.loads((root/'v12-frontage.json').read_text());roads=json.loads((root/'v12-graded-roads.json').read_text())['roads'];rows=base['placements'];state=out/'state.json';start=0
    if state.exists():
        start=json.loads(state.read_text())['nextRoad'];
        for f in sorted(out.glob('batch-*.json')):
            if int(f.stem.split('-')[1])<start:rows.extend(json.loads(f.read_text())['placements'])
    dims=np.array([[a['width'],a['depth']] for a in cat]);kinds=np.array([a['kind'] for a in cat]);by={k:np.flatnonzero(kinds==k) for k in ['house','shop','tower']};h=terrain(*glb(mapfile));lines=s.linestrings(np.array([[r['points'][0][::2],r['points'][-1][::2]] for r in roads]));rt=STRtree(s.buffer(lines,np.array([r['width']/2+r['sidewalk']+.3 for r in roads]),quad_segs=8));old=footprints(rows,cat);initial=len(rows)
    for lo in range(start,min(len(roads),start+limit),batch_size):
        t0=time.time();hi=min(len(roads),lo+batch_size,start+limit);data=[];corners=[]
        for r in roads[lo:hi]:
            rng=np.random.default_rng(1262027+r['id']);a=np.asarray(r['points'][0][::2]);b=np.asarray(r['points'][-1][::2]);d=b-a;L=np.linalg.norm(d);d/=L;n=np.array([-d[1],d[0]]);mid=(a+b)/2;center=21500<mid[0]<28500 and -22000<mid[1]<-14200
            for side in (-1,1):
                k=max(1,int(L/4));kind=rng.random(k);ids=rng.choice(by['house'],k);shop=kind<.055;ids[shop]=rng.choice(by['shop'],shop.sum());tower=(kind>.94)&center;ids[tower]=rng.choice(by['tower'],tower.sum());w,dep=dims[ids].T;s0=rng.uniform(.8,2.8,k) if center else rng.uniform(2,7.5,k);gap=rng.uniform(1,3,k);at=max(15,r['width']+r['sidewalk'])+np.cumsum(np.r_[0,(w+gap)[:-1]]);keep=at+w<L-15;ids=ids[keep];w=w[keep];dep=dep[keep];s0=s0[keep];at=at[keep];c=a+(at+w/2)[:,None]*d+side*(r['width']/2+r['sidewalk']+s0+dep/2)[:,None]*n;yaw=math.atan2(-side*d[1],side*d[0]);basis=np.stack([side*d,side*n]);corners.extend(c[:,None,:]+(U[None,:,:]*np.stack([w,dep],1)[:,None,:]/2)@basis);data.extend(np.stack([ids,np.full(len(ids),r['id']),np.full(len(ids),side),c[:,0],np.zeros(len(ids)),c[:,1],np.full(len(ids),yaw),s0],axis=1))
        if not data:continue
        p=np.array(data);c=np.array(corners);poly=footprints(p,cat);blocked=np.zeros(len(p),bool);blocked[rt.query(poly,predicate='intersects')[0]]=True;ot=STRtree(old);blocked[ot.query(poly,predicate='intersects')[0]]=True;eligible=np.flatnonzero(~blocked);q=c[eligible];probes=np.concatenate([q,(q+np.roll(q,1,axis=1))/2,q.mean(1)[:,None,:]],1);g=np.ma.filled(h(probes[:,:,0],probes[:,:,1]),np.nan);valid=np.isfinite(g).all(1)&(g.min(1)>.3)&(np.ptp(g,axis=1)<=2);eligible=eligible[valid];g=g[valid];tree=STRtree(poly[eligible]);pairs=tree.query(poly[eligible],predicate='intersects');adj=collections.defaultdict(list)
        for i,j in zip(*pairs):
            if i<j:adj[int(i)].append(int(j))
        reject=np.zeros(len(eligible),bool);selected=[]
        for i in range(len(eligible)):
            if not reject[i]:selected.append(i);reject[adj[i]]=True
        selected=np.asarray(selected,int);ids=eligible[selected];g=g[selected];pp=p[ids];pp[:,4]=g.max(1)+.025;new=np.c_[pp,g[:,:4]];new=np.round(new,8);newrows=[[int(r[0]),int(r[1]),int(r[2]),*r[3:].tolist()] for r in new];final=footprints(newrows,cat) if len(newrows) else np.array([],object);assert ot.query(final,predicate='intersects').shape[1]==0;assert rt.query(final,predicate='intersects').shape[1]==0;assert np.all(STRtree(final).query(final,predicate='intersects')[0]==STRtree(final).query(final,predicate='intersects')[1]);old=np.concatenate([old,final]);rows.extend(newrows);report={'roadRange':[lo,hi],'added':len(newrows),'total':len(rows),'candidates':len(p),'seconds':round(time.time()-t0,2)};(out/f'batch-{lo:05}.json').write_text(json.dumps({'report':report,'placements':newrows},separators=(',',':')));state.write_text(json.dumps({'nextRoad':hi,'total':len(rows),'base':base['report']['accepted']}));print(report,flush=True)
    print('ADDED',len(rows)-initial,'TOTAL',len(rows),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage2',type=Path);p.add_argument('map');p.add_argument('out',type=Path);p.add_argument('--batch',type=int,default=800);p.add_argument('--limit',type=int,default=2400);a=p.parse_args();main(a.stage2,a.map,a.out,a.batch,a.limit)

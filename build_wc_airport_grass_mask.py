"""Conservative source-certified 2m airport lawn mask; never synthesize grass polygons.

Source: original translated Airport V4 tiles served by wc_new_city_tiles.
Each accepted 2m cell plus 0.50m margin is wholly inside ONE genuine flat
source grass triangle (existing shader tag 6.12, y=0.10m). Reject if that
expanded square touches the bounding box of ANY non-grass source triangle
that reaches y>=0.08m, including tiny painted markings, structures and
overhead meshes. Conservative AABBs may remove grass, never add it.
All projected coordinates are exact integer decimetres. Existing generated
road/sidewalk masks and colliders also gate the runtime grass callback.
"""
import base64, hashlib, json, struct, sys
from pathlib import Path
import numpy as np
import wc_new_city_tiles as data

DTYPE=np.dtype([('v','<i2',(3,3)),('rgb','u1',(3,))])
N=256
PITCH=20 # decimetres; one 2m cell
HALF=15 # 1.0m cell radius + 0.50m blade spread/precision margin
OFFSET=10
CENTERS=OFFSET+PITCH*np.arange(N,dtype=np.int64)
X,Z=np.meshgrid(CENTERS,CENTERS)
def grass_source(a):
    # Identical specific source material eligibility to wcFacilityMaterial.
    rgb=np.all(a['rgb']==[102,125,77],axis=1)
    ids=np.flatnonzero(rgb)
    v=a['v'][ids].astype(np.float64)*np.array([.1,.01,.1])
    cr=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    area=np.linalg.norm(cr,axis=1)
    good=(np.abs(cr[:,1])>.90*area)&(area>8)&(v[:,:,1].min(1)>-.42)&(v[:,:,1].max(1)<.25)
    result=np.zeros(len(a),dtype=bool);result[ids[good]]=True
    assert np.all(a['v'][result,:,1]==10),'nonplanar source grass; do not guess height'
    return result

def inside_cells(tri):
    # Integer convex half-plane support function proves all four corners
    # (and all interior points) of expanded cell lie inside actual triangle.
    orient=(tri[1,0]-tri[0,0])*(tri[2,1]-tri[0,1])-(tri[1,1]-tri[0,1])*(tri[2,0]-tri[0,0])
    assert orient
    signed=1 if orient>0 else -1
    ok=np.ones((N,N),dtype=bool)
    for a,b in zip(tri,np.roll(tri,-1,axis=0)):
        dx,dz=b-a
        ok&=signed*(dx*(Z-a[1])-dz*(X-a[0]))>=HALF*(abs(dx)+abs(dz))
    return ok

def overlap_ranges(lo,hi):
    # all integer cell centres whose expanded square touches blocker AABB.
    low=(lo-OFFSET-HALF+PITCH-1)//PITCH
    high=(hi-OFFSET+HALF)//PITCH
    valid=np.all((low<=N-1)&(high>=0)&(low<=high),axis=1)
    return np.clip(low[valid],0,N-1),np.clip(high[valid],0,N-1)

def mark_boxes(lo,hi):
    diff=np.zeros((N+1,N+1),dtype=np.int32)
    a,b=overlap_ranges(lo,hi)
    x0,z0=a.T;x1,z1=(b+1).T
    np.add.at(diff,(z0,x0),1);np.add.at(diff,(z1,x0),-1)
    np.add.at(diff,(z0,x1),-1);np.add.at(diff,(z1,x1),1)
    return diff.cumsum(0).cumsum(1)[:N,:N]>0

def encode(mask):
    indexes=np.flatnonzero(mask)
    if not len(indexes):return ''
    groups=np.split(indexes,np.flatnonzero(np.diff(indexes)!=1)+1)
    pairs=[]
    for g in groups:
        assert len(g)<65536
        pairs.extend([int(g[0]),len(g)])
    return base64.b64encode(struct.pack('<'+'H'*len(pairs),*pairs)).decode()

def generate():
    w=data.world();masks={};audit=[]
    ax,az=map(lambda x:int(round(x*10)),w.airport[:2])
    for tx,tz in w.airport_tiles:
        route=f'/api/wc-new-city/airport/{tx}/{tz}';raw=data.route(route)[1]
        a=np.frombuffer(raw,dtype=DTYPE);g=grass_source(a)
        # Exact source global coordinates minus integer tile origin.
        off=np.array([ax-tx*5120,az-tz*5120],dtype=np.int64)
        candidate=np.zeros((N,N),bool)
        for tri in a['v'][g][:,:,[0,2]].astype(np.int64)+off:
            candidate|=inside_cells(tri)
        above=(a['v'][:,:,1].max(1)>=8)&~g
        # AABB of ANY actual non-grass source triangle at/above threshold.
        # Avoid constructing unnecessary large 3D arrays; exact XZ only.
        block_v=a['v'][above][:,:,[0,2]].astype(np.int64)+off
        low=block_v.min(1);high=block_v.max(1);del block_v
        # Also exclude generated actual road AABBs including sidewalks.
        roads=w.tile(14,tx,tz).get('roadMask',[])
        if roads:
            rl=[];rh=[]
            for U,V,width,kind in roads:
                r=width/2+2.10
                rl.append([int(np.floor((min(U[0],V[0])-r-tx*512)*10)),int(np.floor((min(U[1],V[1])-r-tz*512)*10))])
                rh.append([int(np.ceil((max(U[0],V[0])+r-tx*512)*10)),int(np.ceil((max(U[1],V[1])+r-tz*512)*10))])
            low=np.concatenate([low,np.array(rl,dtype=np.int64)]);high=np.concatenate([high,np.array(rh,dtype=np.int64)])
        blocked=mark_boxes(low,high)
        safe=candidate&~blocked
        # Independently certify the exact accepted cells using an integral
        # image over safe cells: not ONE actual source blocker AABB may touch.
        a0,a1=overlap_ranges(low,high)
        integ=np.pad(safe.astype(np.int32),((1,0),(1,0))).cumsum(0).cumsum(1)
        x0,z0=a0.T;x1,z1=(a1+1).T
        hits=integ[z1,x1]-integ[z0,x1]-integ[z1,x0]+integ[z0,x0]
        assert not hits.any(),'unsafe source blocker overlap'
        # Candidate is exact half-plane certification above, not point sampling.
        encoded=encode(safe)
        if encoded:masks[f'{tx},{tz}']=encoded
        audit.append({'tile':[tx,tz],'source_sha256':hashlib.sha256(raw).hexdigest(),
                      'source_triangles':len(a),'grass_triangles':int(g.sum()),
                      'above_non_grass_triangles':int(above.sum()),'candidate_cells':int(candidate.sum()),
                      'blocked_candidates':int((candidate&blocked).sum()),'safe_cells':int(safe.sum()),'safe_area_m2':int(safe.sum())*4,
                      'mask_sha256':hashlib.sha256(safe.tobytes()).hexdigest()})
        print((tx,tz),'grass',int(g.sum()),'candidate',int(candidate.sum()),'safe',int(safe.sum()),flush=True)
    total={'source_tiles':len(audit),'source_triangles':sum(v['source_triangles'] for v in audit),
           'source_grass_triangles':sum(v['grass_triangles'] for v in audit),'safe_cells':sum(v['safe_cells'] for v in audit),
           'safe_area_m2':sum(v['safe_area_m2'] for v in audit),'mask_tiles':len(masks)}
    assert total['source_grass_triangles']==384 and total['safe_cells']>0
    return masks,{'description':__doc__,'cell_metres':2,'blade_margin_metres':.50,'source_y_metres':.10,
                  'non_grass_block_threshold_metres':.08,'totals':total,'tiles':audit}
if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.');out.mkdir(parents=True,exist_ok=True)
    masks,audit=generate()
    literal='const WC_AIRPORT_SOURCE_GRASS='+json.dumps(masks,separators=(',',':'))+';\n'
    (out/'wc_airport_grass_mask.js').write_text(literal)
    audit['mask_data_sha256']=hashlib.sha256(literal.encode()).hexdigest()
    (out/'wc_airport_grass_mask_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    print('TOTAL',audit['totals'],'mask JS bytes',len(literal.encode()))

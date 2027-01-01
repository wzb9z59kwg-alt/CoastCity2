"""Build the tiny interior bank from the existing original Mint CC0 near-pack seats/dashboard.

No generated or substituted seats. Each compact vertex is an exact original
source sample (position, normal, diffuse RGB, material), clustered per actual
seat/dashboard component. The tiny exterior asset and its count stay intact.
Default verifies the embedded bank; use --write to regenerate.
"""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import numpy as np

DT=np.dtype([("pos","<i2",(3,)),("normal","i1",(3,)),("color","u1",(3,)),("mat","<u2")])
START="// WC_TINY_SOURCE_CABINS_BEGIN"
END="// WC_TINY_SOURCE_CABINS_END"
KEYS=("black","classic","luxury","sport","hyper","van","sedan","suv")

def compact(v,grid):
    p=v["pos"].astype(float)
    lo,hi=p.min(0),p.max(0)
    q=(p-lo)/np.maximum(hi-lo,1)
    cells=np.round(q*np.asarray(grid)).astype(int)
    _,inv=np.unique(cells,axis=0,return_inverse=True)
    weight=np.bincount(inv)
    centroid=np.stack([np.bincount(inv,weights=q[:,i])/weight for i in range(3)],axis=1)
    error=np.sum((q-centroid[inv])**2,axis=1)
    # Choose actual vertices (not averaged/invented ones). Preserve extremes
    # where possible so compact seats keep their source seating envelope.
    extremes=np.sum((p==lo)|(p==hi),axis=1)
    order=np.lexsort((np.arange(len(v)),error,-extremes,inv))
    ids=order[np.r_[True,inv[order][1:]!=inv[order][:-1]]]
    face=inv.reshape(-1,3)
    face=face[(face[:,0]!=face[:,1])&(face[:,0]!=face[:,2])&(face[:,1]!=face[:,2])]
    _,unique=np.unique(np.sort(face,axis=1),axis=0,return_index=True)
    result=v[ids[face[np.sort(unique)]].reshape(-1)]
    tri=result["pos"].astype(float).reshape(-1,3,3)
    area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    return result.reshape(-1,3)[area>1e-3].reshape(-1)

def surface(v,x,z):
    tri=v["pos"].astype(float).reshape(-1,3,3)
    a=tri[:,0];e1=tri[:,1]-a;e2=tri[:,2]-a;d=np.array([0.,-1.,0.])
    origin=np.array([x,2500.,z]);h=np.cross(d,e2);det=np.sum(e1*h,axis=1)
    good=abs(det)>1e-10
    inv=np.zeros_like(det);inv[good]=1/det[good]
    q=origin-a;u=inv*np.sum(q*h,axis=1);r=np.cross(q,e1)
    w=inv*np.sum(d*r,axis=1);dist=inv*np.sum(e2*r,axis=1)
    valid=good&(u>=-1e-8)&(w>=-1e-8)&(u+w<=1+1e-8)&(dist>0)
    return float(2500-dist[valid].min()) if np.any(valid) else None

def support_error(original,compact_mesh):
    lo,hi=original["pos"].min(0),original["pos"].max(0)
    delta=hi-lo
    errors=[]
    # Shared normalized seat profile is sampled under the passenger's pelvis
    # and towards the front cushion, avoiding the rear backrest region.
    for fx in (.45,.50,.55):
        for fz in (.60,.70,.80,.85):
            x=float(lo[0]+delta[0]*fx);z=float(lo[2]+delta[2]*fz)
            a,b=surface(original,x,z),surface(compact_mesh,x,z)
            if a is None or b is None:return float("inf")
            errors.append(abs(a-b))
    return max(errors)

def choose(v,dash=False):
    candidates=((3,1,1),(2,2,1),(2,1,2),(4,1,1)) if dash else ((1,1,3),(1,1,4),(1,1,5),(1,2,3),(1,3,2),(1,2,4),(1,3,3))
    options=[]
    for grid in candidates:
        q=compact(v,grid)
        if not len(q):continue
        bounds=max(np.max(abs(q["pos"].min(0)-v["pos"].min(0))),np.max(abs(q["pos"].max(0)-v["pos"].max(0))))
        if bounds>22:continue
        support=0. if dash else support_error(v,q)
        if support>60:continue
        options.append((len(q),support,bounds,grid,q))
    assert options,"no bounded compact source component"
    return min(options,key=lambda o:(o[0],o[1],o[2],o[3]))[-1]

def bank(root):
    manifest=json.loads((root/"wc_texcar_manifest.json").read_text())
    rows={r["key"]:r for r in manifest["vehicles"]}
    seat,dash=(next(x["triangles"] for x in manifest["interiors"] if x["source"]==name) for name in ("car-front-seat.glb","car-interior-dashboard.glb"))
    result={}
    for key in KEYS:
        r=rows[key];p=root/f"wc_texcar_{key}_near.bin.gz";packed=p.read_bytes()
        source_sha=hashlib.sha256(packed).hexdigest();assert source_sha==r["mesh_sha256"]
        raw=gzip.decompress(packed);tail=raw[r["triangles"]*45:]
        assert len(tail)==r["cabin_triangles"]*42
        v=np.frombuffer(tail,DT);seats=2 if key in ("sport","hyper") else 4
        assert len(v)==(seat*seats+dash)*3 and np.all(v["mat"]==0)
        originals=[v[i*seat*3:(i+1)*seat*3] for i in range(seats)]+[v[seats*seat*3:]]
        pieces=[choose(piece,i==seats) for i,piece in enumerate(originals)]
        q=np.concatenate(pieces);parts=[len(x)//3 for x in pieces]
        assert sum(parts)<=150 and all(x>=12 for x in parts),(key,parts)
        result[key]={"parts":parts,"floor":int(min(x["pos"][:,1].min() for x in originals[:seats])),"sha256":source_sha,"data":base64.b64encode(q.tobytes()).decode("ascii")}
        print(key,parts,"source triangles",sum(parts),"cushion max error mm",round(max(support_error(a,b) for a,b in zip(originals[:seats],pieces[:seats])),2))
    return result

def block(root):
    return START+"\nconst wcMoreTinyCabinBank="+json.dumps(bank(root),separators=(",",":"))+";\n"+END

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=Path(__file__).parent)
    parser.add_argument("--source",type=Path)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    target=args.source or args.root/"wc_more_vehicles.js"
    text=target.read_text();i=text.index(START);j=text.index(END,i)+len(END)
    expected=block(args.root)
    if args.write:target.write_text(text[:i]+expected+text[j:])
    else:assert text[i:j]==expected,"embedded CC0 cabin bank differs from original source"
    print("PASS deterministic original tiny cabin bank")

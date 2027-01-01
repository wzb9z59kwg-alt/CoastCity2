"""CPU ray regression for the original vehicle window shells, not a GPU render.

Checks actual CC0 near/mid source geometry, UV atlas mask, and source cabin
occlusion. Front/back pass ordering is correct for visible two-pane rays,
where arbitrary source order can composite the nearer pane underneath the far
one. The normal/reflection blend uses the procedural day branch of the game.
"""
import gzip
import json
import os
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(os.environ.get("WC_TEST_ASSETS", Path(__file__).parent))
UV = np.dtype([("pos", "<i2", (3,)), ("normal", "i1", (3,)), ("uv", "<u2", (2,)), ("tag", "<u2")])
CABIN = np.dtype([("pos", "<i2", (3,)), ("normal", "i1", (3,)), ("rgb", "u1", (3,)), ("tag", "<u2")])
NEAR = {r["key"]: r["triangles"] for r in json.loads((ROOT/"wc_texcar_manifest.json").read_text())["vehicles"]}
MID = {r["key"]: r["triangles"] for r in json.loads((ROOT/"wc_texcar_mid_manifest.json").read_text())}

class Rays:
    def __init__(self, tri, d):
        self.a = tri[:,0]
        self.e1, self.e2 = tri[:,1]-self.a, tri[:,2]-self.a
        self.h = np.cross(d,self.e2)
        self.det = np.sum(self.e1*self.h,axis=1)
        self.good = abs(self.det)>1e-10
        self.inv = np.zeros_like(self.det)
        self.inv[self.good] = 1/self.det[self.good]
        self.d = d

    def hit(self,O):
        q = O-self.a
        u = self.inv*np.sum(q*self.h,axis=1)
        r = np.cross(q,self.e1)
        w = self.inv*np.sum(self.d*r,axis=1)
        dist = self.inv*np.sum(self.e2*r,axis=1)
        ix = np.flatnonzero(self.good&(u>1e-5)&(w>1e-5)&(u+w<1-1e-5)&(dist>0))
        return ix,dist[ix],u[ix],w[ix],self.det[ix]

def pane_pixels(v,ix,u,w,im):
    uv=(v["uv"][ix,0]*(1-u-w)[:,None]+v["uv"][ix,1]*u[:,None]+v["uv"][ix,2]*w[:,None])/65535
    P=np.clip(np.round(uv*1023).astype(int),0,1023)
    # Test strong pane pixels only; do not make a claim about antialiased edge.
    return im[P[:,1],P[:,0]]>210

def norm(v):
    return v/(np.linalg.norm(v) or 1)

def shade(n,d):
    v=-d
    n=norm(n)
    fr=(1-abs(np.dot(v,n)))**3
    r=d-2*np.dot(d,n)*n
    # Actual shader's procedural sky gradient plus horizon haze; daytime
    # clear-sky reference colors. No invented user paint or added opacity.
    horizon=np.array([.63,.78,.92])
    zenith=np.array([.15,.38,.76])
    h=max(0,r[1])
    sky=horizon+(zenith-horizon)*min(1,h)**.58
    haze=np.exp(-max(0,r[1])*9)*.22
    sky=sky*(1-haze)+horizon*haze
    color=np.array([.16,.27,.32])*(.75-.60*fr)+sky*(.25+.60*fr)
    return color,.13+.34*fr

def inspect(key,level,counts):
    data=gzip.decompress((ROOT/f"wc_texcar_{key}_{level}.bin.gz").read_bytes())
    end=counts[key]*3*15
    v=np.frombuffer(data[:end],dtype=UV).reshape(-1,3)
    cabin=np.frombuffer(data[end:],dtype=CABIN).reshape(-1,3)
    tags=v["tag"][:,0]
    pi=np.where((tags>=401)&(tags<=404))[0]
    panes=v[pi]
    pos=panes["pos"].astype(float)*.001
    n=panes["normal"].astype(float)
    alignment=(np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])*n.mean(1)).sum(1)
    assert np.mean(alignment>0)>.98, (key,level,"unexpected source winding")
    im=np.asarray(Image.open(ROOT/f"wc_texcar_{key}.webp").convert("RGBA"))[:,:,3]
    count=wrong=changed=0
    peak=0
    for side in (-1,1):
        for angle in (0,.39):
            d=norm(np.array([-side*np.cos(angle),-.03,np.sin(angle)]))
            a=Rays(pos,d)
            full=Rays(v["pos"].astype(float)*.001,d)
            seats=Rays(cabin["pos"].astype(float)*.001,d)
            for y in (np.linspace(pos[:,:,1].min(),pos[:,:,1].max(),31) if key in ("hyper","sport","black","luxury") else np.linspace(.59,1.66,17)):
                for z in (np.linspace(pos[:,:,2].min(),pos[:,:,2].max(),31) if key in ("hyper","sport","black","luxury") else np.linspace(-1.3,1.05,19)):
                    O=np.array([0,y,z])-d*4
                    ix,dist,u,w,det=a.hit(O)
                    valid=pane_pixels(panes,ix,u,w,im)
                    ix,dist,u,w,det=ix[valid],dist[valid],u[valid],w[valid],det[valid]
                    if len(ix)!=2: continue
                    near=int(np.argmin(dist));far=1-near
                    # Front-facing outward near pane, back-facing far pane.
                    if det[near]<=0 or det[far]>=0: continue
                    j,dd,uu,ww,_=full.hit(O)
                    glass=(tags[j]>=401)&(tags[j]<=404)&pane_pixels(v,j,uu,ww,im)
                    if np.any((dd<dist[far]-.001)&~glass): continue
                    _,cdd,*_=seats.hit(O)
                    if np.any(cdd<dist[far]-.001): continue
                    count+=1
                    # The source mesh draw order is raw triangle index.
                    if pi[ix[near]]>pi[ix[far]]: continue
                    wrong+=1
                    colors=[]
                    for aidx in (near,far):
                        i=ix[aidx]
                        normal=n[i,0]*(1-u[aidx]-w[aidx])+n[i,1]*u[aidx]+n[i,2]*w[aidx]
                        colors.append(shade(normal,d))
                    (cn,an),(cf,af)=colors
                    # Source-over on identical opaque background: order error
                    # is exactly a_near*a_far*(nearColor-farColor).
                    error=float(np.max(abs(an*af*(cn-cf))))
                    peak=max(peak,error)
                    if error>.0001: changed+=1
    assert count>5 and wrong>1 and changed>0, (key,level,count,wrong,changed)
    print(f"{key:7} {level:4}: {count:3} clear two-pane rays, {wrong:3} wrong original order, {changed:3} compositing changed, peak delta {peak:.4f}")
    return count,wrong,changed

if __name__=="__main__":
    total=np.zeros(3,dtype=int)
    for key in NEAR:
        for level,counts in (("near",NEAR),("mid",MID)):
            total+=inspect(key,level,counts)
    print(f"PASS 16 real source UV variants, {total[0]} clear pane rays, {total[1]} original-order inversions, {total[2]} nontrivial order-dependent colors")

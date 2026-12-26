"""Experimental non-lowering constrained asphalt grade correction on one tile.
Do not replace production paving or paint until adjoining sidewalks/curbs are revalidated.
"""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from v12_markings import asphalt
from v12_source_geometry import write_glb

def slope(t):
 n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);return np.hypot(n[:,0],n[:,2])/np.abs(n[:,1])

def solve(source,out,limit=.1,maxraise=2.):
 o,t=asphalt(source);flat=t.reshape(-1,3);xz=flat[:,[0,2]];v,inv=np.unique(xz,axis=0,return_inverse=True);f=inv.reshape(-1,3);y=np.full(len(v),-np.inf);np.maximum.at(y,inv,flat[:,1]);assert np.isfinite(y).all();assert np.max(y[inv]-flat[:,1])<.001
 d=v[f[:,1:]]-v[f[:,0,None]];M=np.linalg.inv(d);coeff=np.concatenate([-M.sum(axis=2)[:,:,None],M],axis=2);grad=np.einsum('tij,tj->ti',coeff,y[f]);rows=np.repeat(np.arange(len(f)*2),3);cols=np.repeat(f,2,axis=0).ravel();A=coo_matrix((coeff.ravel(),(rows,cols)),shape=(len(f)*2,len(v))).tocsr();from scipy.sparse import vstack
 # Preserve tile edges to prevent new height gaps across adjacent road tiles.
 fixed=np.any((v<=1e-5)|(v>=512-1e-5),axis=1);bounds=[(0,0 if fix else maxraise) for fix in fixed];c=np.ones(len(v));res=linprog(c,A_ub=vstack([A,-A]),b_ub=np.r_[limit-grad.ravel(),limit+grad.ravel()],bounds=bounds,method='highs')
 if not res.success:print({'file':source.name,'solved':False,'reason':res.message});return None
 corrected=t.copy();corrected[:,:,1]=(y+res.x)[f];before=slope(t);after=slope(corrected.astype('f4').astype(float));report=dict(file=source.name,solved=True,triangles=len(t),oldMax=float(before.max()),newMax=float(after.max()),oldOver30=int((before>.3).sum()),newOver30=int((after>.3).sum()),oldOver15=int((before>.15).sum()),newOver15=int((after>.15).sum()),raisedVertices=int((res.x>1e-5).sum()),maxRaise=float(res.x.max()),fixedTileBoundaryVertices=int(fixed.sum()),limitations='Asphalt-only experimental patch; curbs, sidewalks, markings and vehicle dynamics not integrated.');assert np.min(corrected[:,:,1]-t[:,:,1])>=-1e-6;assert np.max(np.abs(res.x[fixed]),initial=0)==0
 out.mkdir(parents=True,exist_ok=True);write_glb(out/source.name,[('Asphalt',(.105,.115,.12),corrected)],o.tolist());(out/(source.stem+'.json')).write_text(json.dumps(report,indent=2));print(report);return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--limit',type=float,default=.1);p.add_argument('--maxraise',type=float,default=2);a=p.parse_args();solve(a.source,a.out,a.limit,a.maxraise)

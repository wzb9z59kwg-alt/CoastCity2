"""Generate compact original-source vehicle LODs from the existing CC0 source-derived packed meshes.

Each material and individual wheel side has its own clustering domain; actual
source vertices and their UV-sampled colors are retained. The source data is
not replaced by boxes or generic wheels. Produces reproducible gzip artifacts.
"""
import gzip, hashlib, json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).parent
DT=np.dtype([('p','<i2',(3,)),('n','i1',(3,)),('c','u1',(3,)),('m','<u2')])
def lod(src,cell):
    v=np.frombuffer(gzip.decompress(src.read_bytes()),DT);assert len(v)%3==0
    tri=v.reshape(-1,3); assert (tri['m']==tri['m'][:,0:1]).all()
    # Protect independent painted, glass, wheel/tire, trim/light parts.
    material=tri['m'][:,0].astype(int)
    side=(tri['p'][:,:,0].mean(axis=1)>0).astype(int)
    group=material*2+np.where(material>=10000,side,0)
    chunks=[]
    for tag in np.unique(group):
        data=tri[group==tag].reshape(-1);m=int(tag//2)
        # Window edge and wheel boundaries need finer grids than painted body.
        spacing=cell*(.72 if 401<=m<=404 else .75 if m>=10000 else 1.)
        grid=np.round(data['p'].astype(float)/spacing).astype(np.int32)
        _,idx,inv=np.unique(grid,axis=0,return_index=True,return_inverse=True)
        face=inv.reshape(-1,3);face=face[(face[:,0]!=face[:,1])&(face[:,0]!=face[:,2])&(face[:,1]!=face[:,2])]
        if not len(face):
            # Tiny light/trim components can be smaller than the cell. Keep a
            # largest real source triangle rather than deleting the material.
            original=data.reshape(-1,3)
            a=original['p'].astype(float);area=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)
            chunks.append(original[int(np.argmax(area))].reshape(-1));continue
        _,u=np.unique(np.sort(face,axis=1),axis=0,return_index=True)
        output=data[idx[face[np.sort(u)]].reshape(-1)]
        chunks.append(output)
    result=np.concatenate(chunks);assert len(result)%3==0
    assert set(np.unique(result['m']))==set(np.unique(v['m']))
    return result
def write(key,level,src,spacing):
    q=lod(src,spacing);p=ROOT/f'wc_morecar_{key}_{level}.bin.gz'
    p.write_bytes(gzip.compress(q.tobytes(),mtime=0,compresslevel=7))
    print(key,level,len(q)//3, p.stat().st_size)
    info={'key':key,'lod':level,'derived_from':src.name,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'triangles':len(q)//3,'gzip_bytes':p.stat().st_size,'bounds':[q['p'].min(0).tolist(),q['p'].max(0).tolist()],'material_tags':list(map(int,np.unique(q['m'])))}
    return info
out=[]
for k in ('sedan','suv'):
    src=ROOT/f'wc_reference_{k}.bin.gz'
    out.append(write(k,'mid',src,155))
for k in ('black','classic','luxury','sport','hyper','van','sedan','suv'):
    out.append(write(k,'tiny',ROOT/f'wc_morecar_{k}_mid.bin.gz',250))
(ROOT/'wc_source_vehicle_compact_provenance.json').write_text(json.dumps(out,indent=2)+'\n')

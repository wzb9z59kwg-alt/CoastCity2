"""Exact Classic startup acceleration; no source geometry or route changes."""
from pathlib import Path
JS=Path(__file__).with_name('wc_classic_startup_cpu.js').read_bytes()+b'\n'
def apply(source):
    def one(a,b):
        nonlocal source
        if isinstance(a,str):a=a.encode()
        if isinstance(b,str):b=b.encode()
        if source.count(a)!=1:raise RuntimeError('Classic startup anchor '+repr(a[:100]))
        source=source.replace(a,b,1)
    first=source.index(b'function ccSignalRoadDistance(');last=source.index(b'function ccSignalFailed(',first)
    source=source[:first]+JS+source[last:]
    # The original Mesh.tri normal and Float32 data are bit-identical;
    # remove per-triangle temporary arrays, spread and callback allocations.
    one('tri(a,b,c,col,m=0,ns=null){let n=norm(cross(sub(b,a),sub(c,a)));[a,b,c].forEach((p,i)=>this.v.push(...p,...(ns?ns[i]:n),...col,m))}',
        'tri(a,b,c,col,m=0,ns=null){if(a.length!==3||b.length!==3||c.length!==3||col.length!==3||ns&&(ns.length!==3||ns.some(v=>!v||v.length!==3))){let n=norm(cross(sub(b,a),sub(c,a)));[a,b,c].forEach((p,i)=>this.v.push(...p,...(ns?ns[i]:n),...col,m));return;}let x=b[0]-a[0],y=b[1]-a[1],z=b[2]-a[2],X=c[0]-a[0],Y=c[1]-a[1],Z=c[2]-a[2],nx=y*Z-z*Y,ny=z*X-x*Z,nz=x*Y-y*X,L=Math.hypot(nx,ny,nz)||1;nx/=L;ny/=L;nz/=L;let u=col[0],v=col[1],w=col[2],A=ns?ns[0]:null,B=ns?ns[1]:null,C=ns?ns[2]:null;this.v.push(a[0],a[1],a[2],A?A[0]:nx,A?A[1]:ny,A?A[2]:nz,u,v,w,m,b[0],b[1],b[2],B?B[0]:nx,B?B[1]:ny,B?B[2]:nz,u,v,w,m,c[0],c[1],c[2],C?C[0]:nx,C?C[1]:ny,C?C[2]:nz,u,v,w,m)}')
    # Conservative bounding rejection; exact rotated hit formula unchanged.
    one('function boxHit(x,z,r,o){let dx=x-o.x,dz=z-o.z,a=o.a||0,X=Math.cos(a)*dx-Math.sin(a)*dz,Z=Math.sin(a)*dx+Math.cos(a)*dz;',
        'function boxHit(x,z,r,o){let dx=x-o.x,dz=z-o.z;if(o.w>=0&&o.d>=0&&r>=0){const reach=(o.w+o.d)/2+r+1e-7;if(Math.abs(dx)>reach||Math.abs(dz)>reach)return false;}let a=o.a||0,X=Math.cos(a)*dx-Math.sin(a)*dz,Z=Math.sin(a)*dx+Math.cos(a)*dz;')
    one('const segs=wcRoadSegments(roads);let best=Infinity,angle=0;','const segs=wcStartupHouseRoadSegments(roads);let best=Infinity,angle=0;')
    # The score is at least distance to the segment minus half road width;
    # reject provably worse boxes, preserving exact floating-point scores/ties.
    one('for(const r of segments){const t=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/r.l)),vx=r.a[0]+t*r.dx-x,vz=r.a[1]+t*r.dz-z,dist=Math.hypot(vx,vz);',
        'for(const r of segments){if(Number.isFinite(best)){const X=r.a[0]+r.dx,Z=r.a[1]+r.dz,bx=Math.max(0,Math.min(r.a[0],X)-x,x-Math.max(r.a[0],X)),bz=Math.max(0,Math.min(r.a[1],Z)-z,z-Math.max(r.a[1],Z)),lim=best+r.w/2+1e-7;if(bx*bx+bz*bz>lim*lim)continue;}const t=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/r.l)),vx=r.a[0]+t*r.dx-x,vz=r.a[1]+t*r.dz-z,dist=Math.hypot(vx,vz);')
    one('const model=wcFacadeDoor(width),c=Math.cos(e.a),s=Math.sin(e.a);','const model=wcStartupEntrance(width),c=Math.cos(e.a),s=Math.sin(e.a);')
    first=source.index(b'function buildRealWorld(');last=source.index(b'// CoastOS uses existing gameplay state',first);body=source[first:last]
    def local(old,new):
        nonlocal body
        a,b=old.encode(),new.encode()
        if body.count(a)!=1:raise RuntimeError('Classic world point anchor '+repr(a))
        body=body.replace(a,b,1)
    local('let seen=[];for(let e of edges)', 'const doorNear=wcStartupPointIndex(doors),propNear=wcStartupPointIndex(props),seen=wcStartupPointIndex();for(let e of edges)')
    local('if(seen.some(p=>D(p,q)<8))continue;seen.push(q);','if(seen.near(q,8))continue;seen.add(q);')
    local('!doors.some(d=>D(d,g)<2)','!doorNear.near(g,2)')
    local('doors.some(d=>D(d,g)<3)||props.some(p=>D(p,g)<.7)','doorNear.near(g,3)||propNear.near(g,.7)')
    local('let targets=[...doors,...content.finds,...content.jobs.flatMap(j=>j.points)];','const targetNear=wcStartupPointIndex([...doors,...content.finds,...content.jobs.flatMap(j=>j.points)]);')
    local('targets.some(p=>D(p,{x:xx,z:zz})<3)||props.some(p=>D(p,{x:xx,z:zz})<2)','targetNear.near({x:xx,z:zz},3)||propNear.near({x:xx,z:zz},2)')
    local('doors.some(d=>D(d,p)<2)','doorNear.near(p,2)')
    source=source[:first]+body+source[last:]
    first=source.index(b'function makeLifeContent(');last=source.index(b'function lifeInterior(',first);body=source[first:last]
    local('for(let e of edges){if(e.u.i>e.v.i)continue;','const doorNear=wcStartupPointIndex(doors),propNear=wcStartupPointIndex(props),nearBlocks=wcSpatialBuildings(blocks,wcRectBounds);for(let e of edges){if(e.u.i>e.v.i)continue;')
    local('doors.some(o=>o&&D(o,q)<5)||blocks.some(o=>hit(q.x,q.z,1.05,o))||props.some(o=>D(o,q)<1.6)','doorNear.near(q,5)||nearBlocks(q.x,q.z,1.05).some(o=>hit(q.x,q.z,1.05,o))||propNear.near(q,1.6)')
    local('let used=[];function pick(gap){let i=pool.findIndex(q=>used.every(o=>D(o,q)>=gap));','let used=[],usedNear=wcStartupPointIndex();function pick(gap){let i=pool.findIndex(q=>!usedNear.near(q,gap));')
    local('used.push(q);return q;','used.push(q);usedNear.add(q);return q;')
    local('let stops=used.filter(q=>!props.some(o=>D(o,q)<1.5))','const allPropNear=wcStartupPointIndex(props);let stops=used.filter(q=>!allPropNear.near(q,1.5))')
    source=source[:first]+body+source[last:]
    return source

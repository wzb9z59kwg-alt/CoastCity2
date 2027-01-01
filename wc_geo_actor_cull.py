"""Conservative main-pass frustum culling of ordinary world pedestrians.

The exact camera projection already submitted to WebGL is authoritative.
Never cull simulation, route, collisions, ragdolls, shadows or reflections.
"""
OLD=b'function drawGeoLife(t,p,now){const v=lifeFor(t);for(const q of v.people){if(D(q,p)>100||wetAt(q.x,q.z)||collides(q.x,q.z))continue;geoY=q.wcSourceGround??heightAt(q.x,q.z);human(q,q.phase||0,q.kind);geoY=0;}}'
NEW=b'''// Exact submitted camera clip planes, padded well beyond a source adult
// rig's body and animation extents. Do nothing on invalid projection.
function wcGeoActorPlanes(matrix){
 if(!matrix||matrix.length!==16||!Array.from(matrix).every(Number.isFinite))return null;
 const planes=[];
 for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
  const A=matrix[3]+sign*matrix[axis],B=matrix[7]+sign*matrix[4+axis],C=matrix[11]+sign*matrix[8+axis],D=matrix[15]+sign*matrix[12+axis];
  // World axes: x,z +/- 3m, y from -2.8 to +4.4m relative to
  // the exact ground. More generous than any source standing/fall pose.
  planes.push([A,B,C,D+3*(Math.abs(A)+Math.abs(C))+3.6*Math.abs(B)+1e-4]);
 }
 return planes;
}
function wcGeoActorVisible(planes,x,y,z){
 if(!planes||![x,y,z].every(Number.isFinite))return true;
 y+=.8;
 for(const [A,B,C,D] of planes)if(A*x+B*y+C*z+D<0)return false;
 return true;
}
function drawGeoLife(t,p,now,clip=null){
 const v=lifeFor(t);
 for(const q of v.people){
  if(D(q,p)>100)continue;
  // Ragdoll joints can travel beyond the root's conservative source bounds.
  // Never cull them here. Keep normal camera-independent physics and
  // authored terrain checks; only skip provably offscreen skinning/draws.
  let y;
  if(clip&&!q.wcRagdoll){y=q.wcSourceGround??heightAt(q.x,q.z);if(!wcGeoActorVisible(clip,q.x,y,q.z))continue;}
  if(wetAt(q.x,q.z)||collides(q.x,q.z))continue;
  geoY=y??q.wcSourceGround??heightAt(q.x,q.z);human(q,q.phase||0,q.kind);geoY=0;
 }
}'''
def apply(source):
    if source.count(OLD)!=1:
        raise RuntimeError('geo actor draw anchor')
    source=source.replace(OLD,NEW,1)
    start=source.index(b'render=function(){if(!activated||roomAt){')
    end=source.index(b'const oldGameFrame=gamePolishFrame;',start)
    part=source[start:end]
    pairs=(
      (b'gl.uniformMatrix4fv(U.vp,false,wcP2Frame?wcP2Frame.vp:mul(projection(w/h,c.fov,c.off),look(c.e,c.t)));',
       b'const wcGeoMainVP=wcP2Frame?wcP2Frame.vp:mul(projection(w/h,c.fov,c.off),look(c.e,c.t));gl.uniformMatrix4fv(U.vp,false,wcGeoMainVP);const wcGeoActorClip=wcNewCity?wcGeoActorPlanes(wcGeoMainVP):null;'),
      (b'drawGeoLife(t,p,performance.now());',b'drawGeoLife(t,p,performance.now(),wcGeoActorClip);'),
    )
    for old,new in pairs:
        if part.count(old)!=1:
            raise RuntimeError('geo actor camera anchor '+repr(old[:100]))
        part=part.replace(old,new,1)
    return source[:start]+part+source[end:]

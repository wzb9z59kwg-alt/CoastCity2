"""Install the V12 streaming runtime before live-script packaging."""
from pathlib import Path


def install_world_runtime(source: bytes) -> bytes:
    start = b"function wcV12ChunkStreamer("
    end = b"function wcV12DrawAsset("
    if source.count(start) != 1 or source.count(end) != 1:
        raise RuntimeError("V12 world runtime: incompatible streamer anchors")
    a, b = source.index(start), source.index(end)
    if a >= b:
        raise RuntimeError("V12 world runtime: reversed streamer anchors")
    runtime = Path(__file__).with_name("engine_world_runtime.js").read_bytes()
    if b"</script" in runtime.lower():
        raise RuntimeError("V12 world runtime: unsafe script boundary")
    adapter = b"""
let wcWorldAssetPool;
function wcV12ChunkStreamer(entries, options={}){
 if(!wcWorldAssetPool)wcWorldAssetPool=globalThis.WCWorldRuntime.createAssetPool(
   url=>fetch(url).then(response=>globalThis.WCGeometry.boundedResponse(response)).then(wcV12UploadGLB),
   parts=>{for(const part of parts)if(part.mesh.b)gl.deleteBuffer(part.mesh.b);bound=null;}
 );
 return globalThis.WCWorldRuntime.createWorldStreamer(entries,wcWorldAssetPool,wcV12DrawAsset,options);
}
"""
    physics = Path(__file__).with_name("engine_physics_runtime.js").read_bytes()
    if b"</script" in physics.lower():
        raise RuntimeError("V12 physics runtime: unsafe script boundary")
    motion = Path(__file__).with_name("engine_motion_runtime.js").read_bytes()
    if b"</script" in motion.lower():
        raise RuntimeError("V12 motion runtime: unsafe script boundary")
    result = source[:a] + runtime + b"\n" + physics + b"\n" + motion + b"\n" + adapter + source[b:]
    assets = Path(__file__).with_name("engine_asset_runtime.js").read_bytes()
    if b"</script" in assets.lower():
        raise RuntimeError("V12 asset runtime: unsafe script boundary")
    glb_start, glb_end = b"function wcV12DecodeGLB(", b"function wcV12UploadGLB("
    if result.count(glb_start) != 1 or result.count(glb_end) != 1:
        raise RuntimeError("V12 asset runtime: incompatible GLB anchors")
    lo, hi = result.index(glb_start), result.index(glb_end)
    if lo >= hi:
        raise RuntimeError("V12 asset runtime: reversed GLB anchors")
    result = result[:lo] + assets + b"\n" + b"""
function wcV12DecodeGLB(buffer){return globalThis.WCAssets.parseGLB(buffer);}
function wcV12Geometry(buffer){return globalThis.WCAssets.decodeGeometry(buffer).geometry;}
""" + result[hi:]
    upload = b"const {doc}=wcV12DecodeGLB(buffer),geo=wcV12Geometry(buffer),out=[]"
    if result.count(upload) != 1:
        raise RuntimeError("V12 asset runtime: incompatible upload anchor")
    result = result.replace(upload, b"const {doc,geometry:geo}=globalThis.WCAssets.decodeGeometry(buffer),out=[]", 1)
    geometry = Path(__file__).with_name("engine_geometry_runtime.js").read_bytes()
    if b"</script" in geometry.lower():
        raise RuntimeError("V12 geometry runtime: unsafe script boundary")
    # Place the module before the first scene construction; all globals are
    # available by the time the original init routine runs.
    runtime_anchor = b"/* Collision queries and transactional asset IO. */"
    if runtime_anchor in result:
        raise RuntimeError("V12 geometry runtime: already installed")
    insertion = b"function wcV12DecodeGLB(buffer){"
    if result.count(insertion) != 1:
        raise RuntimeError("V12 geometry runtime: incompatible module anchor")
    result = result.replace(insertion, geometry + b"\n" + insertion, 1)
    spatial_start = b"function cc36Nearby(list,x,z,r=1){"
    spatial_end = b"\nfunction nearestNode(p){"
    if result.count(spatial_start) != 1:
        raise RuntimeError("V12 geometry runtime: incompatible spatial anchor")
    lo = result.index(spatial_start)
    hi = result.index(spatial_end, lo)
    if hi - lo > 2000:
        raise RuntimeError("V12 geometry runtime: unexpected spatial span")
    result = result[:lo] + b"""
function cc36Nearby(list,x,z,r=1){
 if(!cc36Nearby.index)cc36Nearby.index=globalThis.WCGeometry.createNearbyIndex(globalThis.WCWorldRuntime.SpatialGrid);
 return cc36Nearby.index(list,x,z,r);
}
cc36Nearby.invalidate=function(list){cc36Nearby.index?.invalidate(list);};
""" + result[hi:]
    begin, stop = b"function wcV12UploadGLB(buffer){", b"const wcV12AssetCache=new Map();"
    lo, hi = result.index(begin), result.index(stop)
    if lo >= hi:
        raise RuntimeError("V12 geometry runtime: reversed GPU anchors")
    original = result[lo:hi]
    if original.count(b"mesh:wcV12NativeMesh(p,n,colors)") != 1:
        raise RuntimeError("V12 scene runtime: incompatible GPU upload")
    scene = Path(__file__).with_name("engine_scene_runtime.js").read_bytes()
    if b"</script" in scene.lower():
        raise RuntimeError("V12 scene runtime: unsafe script boundary")
    adapter = b"""
function wcV12UploadGLB(buffer){
 const transaction=globalThis.WCGeometry.createUploadTransaction(wcV12NativeMesh,m=>{if(m.b)gl.deleteBuffer(m.b);bound=null;});
 return globalThis.WCScene.uploadScene(buffer,globalThis.WCAssets.decodeGeometry,transaction);
}
"""
    mesh_query = Path(__file__).with_name("engine_mesh_query.js").read_bytes()
    if b"</script" in mesh_query.lower():
        raise RuntimeError("V12 mesh query: unsafe script boundary")
    picker = b"""
function wcV12CreateAssetPicker(buffer){
 const {doc,geometry}=globalThis.WCAssets.decodeGeometry(buffer);
 return globalThis.WCMeshQuery.createScenePicker(globalThis.WCScene.sceneParts(doc,geometry));
}
"""
    result = result[:lo] + scene + b"\n" + mesh_query + b"\n" + adapter + picker + result[hi:]
    walk = b"const ox=p.x,oz=p.z;movePerson(p,vx*dt,vz*dt);"
    if result.count(walk) != 1:
        raise RuntimeError("V12 motion runtime: incompatible walk anchor")
    return result.replace(walk, b"const ox=p.x,oz=p.z;if(p===player&&!roomAt)globalThis.WCMotion.substepWalk(p,vx*dt,vz*dt,movePerson);else movePerson(p,vx*dt,vz*dt);", 1)

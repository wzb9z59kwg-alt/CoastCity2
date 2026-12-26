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
   url=>fetch(url).then(response=>{if(!response.ok)throw Error('GLB HTTP '+response.status);return response.arrayBuffer();}).then(wcV12UploadGLB),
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
    walk = b"const ox=p.x,oz=p.z;movePerson(p,vx*dt,vz*dt);"
    if result.count(walk) != 1:
        raise RuntimeError("V12 motion runtime: incompatible walk anchor")
    return result.replace(walk, b"const ox=p.x,oz=p.z;if(p===player&&!roomAt)globalThis.WCMotion.substepWalk(p,vx*dt,vz*dt,movePerson);else movePerson(p,vx*dt,vz*dt);", 1)

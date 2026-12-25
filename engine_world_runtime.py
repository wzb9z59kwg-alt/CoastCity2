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
    return source[:a] + runtime + b"\n" + physics + b"\n" + adapter + source[b:]

"""Late source patch, merge-compatible with explicit New City canopy ownership."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()+b'\n'
def apply(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError('far street source anchor '+repr(a[:90])+': '+str(source.count(a)))
  source=source.replace(a,b,1)
 one(b'function wcFurnitureDrawTile(',JS+b'function wcFurnitureDrawTile(')
 one(b'wcOriginalLoad();if(!wcTreeLeafBind()||!wcOriginalPack)return;',b'wcOriginalLoad();if(!wcOriginalPack)return;const farDetails=!shadow&&newCity?wcStreetFarDrawTile(t,eye):null;if(!wcTreeLeafBind())return;')
 one(b' wcCanopyDisposeTile(t);',b' wcCanopyDisposeTile(t);wcStreetFarDispose(t);')
 one(b"+(treeClaimed?'-no-tree':''),key=",b"+(treeClaimed?'-no-tree':'')+(farDetails?.lamp.has(cell)?'-no-lamp':'')+(farDetails?.bench.has(cell)?'-no-bench':''),key=")
 one(b"if(treeClaimed&&a.kind==='tree'||",b"if(treeClaimed&&a.kind==='tree'||farDetails?.[a.kind]?.has(cell)||")
 one(b'if(wcNewCity)wcCanopyPrepare(wcOrderedTiles,c.e,wcFurnitureTier(),p);',b'if(wcNewCity){wcCanopyPrepare(wcOrderedTiles,c.e,wcFurnitureTier(),p);wcStreetFarPrepare(wcOrderedTiles,c.e,wcFurnitureTier(),p);}')
 return source

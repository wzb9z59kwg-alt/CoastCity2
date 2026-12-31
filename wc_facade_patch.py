"""Install module files beside server.py and call facade_patch on final HTML bytes."""
from pathlib import Path
def facade_patch(source):
    js=b'\n'.join(Path(__file__).with_name(name).read_bytes() for name in ('wc_facade_data.js','wc_facade_complete_data.js','wc_facade_runtime.js'))
    def one(a,b):
        nonlocal source
        if source.count(a)!=1: raise RuntimeError('Facade anchor changed: '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'function wcDrawOriginal(list,ox,oy,oz){',js+b'\nfunction wcDrawOriginal(list,ox,oy,oz){')
    one(b"  if(a.kind==='tree'){",b"  if(a.kind==='facade'){wcDrawFacade(a,x,y,z,dist);continue;}\n  if(a.kind==='tree'){")
    one(b'function cc50CityBuilding(m,x,z,w,d,h,col,style,seed){\n',b'function cc50CityBuilding(m,x,z,w,d,h,col,style,seed){\n return ccIVCompactHouse(m,x,z,w,d,h,col,((style%3)+3)%3);\n')
    one(b'body,d-.22,col,2+wcFamily*.10);',b'body,d-.22,col,2+wcFamily*.10);wcRegisterFacade(m,x,z,w,d,h,col,style,body);')
    one(b'function render(){if(!active())',b'function render(){wcFacadePass=false;if(!active())')
    # Reset budget only after shadow pass; shadows use existing backing shell.
    one(b'const wcP2Frame=wcP2Begin(c,w,h,inside);',b'wcFacadeBegin();const wcP2Frame=wcP2Begin(c,w,h,inside);')
    one(b'const model=wcEntranceDecoration(width),c=Math.cos(e.a),s=Math.sin(e.a);',b'const model=wcFacadeDoor(width),c=Math.cos(e.a),s=Math.sin(e.a);')
    return source

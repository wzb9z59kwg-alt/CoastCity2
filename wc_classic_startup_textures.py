"""Warm exact outdoor source textures without monopolizing one frame."""
from pathlib import Path
JS=Path(__file__).with_name('wc_classic_startup_textures.js').read_bytes()+b'\n'
def apply(source):
    def one(a,b):
        nonlocal source
        if isinstance(a,str):a=a.encode()
        if isinstance(b,str):b=b.encode()
        if source.count(a)!=1:raise RuntimeError('Classic texture startup anchor '+repr(a[:100]))
        source=source.replace(a,b,1)
    # Replace only the old image onload batch; retain current texture binding,
    # uniforms, filters and original source name.
    begin=source.index(b'function wcTreeLeafBind(){')
    end=source.index(b' gl.uniform1i(wcTreeLeafTexLoc,7);',begin)
    a=source.index(b' if(!wcTreeLeafAsked&&',begin,end)
    source=source[:a]+b' wcTreeLeafRequest();\n'+source[end:]
    one(b'function wcTreeLeafBind(){',JS+b'function wcTreeLeafBind(){')
    # Split coast texture construction from shader uniform binding so it can be
    # warmed in the menu without altering the currently bound shader program.
    start=source.index(b'function ccIVBindCoast(inside){')
    end=source.index(b'// Original tileable baked material maps',start)
    chunk=source[start:end]
    a=chunk.index(b' if(!ccIVBindCoast.tex){')
    b=chunk.index(b' if(!ccIVBindCoast.tex)return;',a)
    create=chunk[a:b]
    create=create.replace(b' if(!ccIVBindCoast.tex){',b' if(!ccIVBindCoast.tex&&!ccIVBindCoast.failed){const wcOldUnit=gl.getParameter(gl.ACTIVE_TEXTURE);',1)
    create=create.replace(b'finally{gl.activeTexture(gl.TEXTURE0);}',b'finally{gl.activeTexture(wcOldUnit);}',1)
    if b'wcOldUnit' not in create:raise RuntimeError('Coast warm state')
    source=source[:start]+b'function ccIVPrepareCoastTexture(){\n'+create+b' return !!ccIVBindCoast.tex;\n}\n'+chunk[:a]+b' if(!ccIVBindCoast.tex)ccIVPrepareCoastTexture();\n'+chunk[b:]+source[end:]
    one(b'wcFinishBoot();\nrequestAnimationFrame(frame);',b'wcFinishBoot();\nwcStartupPrewarm();\nrequestAnimationFrame(frame);')
    return source

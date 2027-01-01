"""Install the bounded WebGL state cache at actual context creation."""
from pathlib import Path
def apply(source):
    anchor=b"window.ccGraphicsBackend=cc44Backend.modern?'WebGL 2':'WebGL 1';"
    if source.count(anchor)!=1:
        raise RuntimeError("GL state cache context anchor mismatch")
    module=Path(__file__).with_name("wc_gl_state.js").read_bytes()
    return source.replace(anchor,module+b"\nwcInstallGLStateCache(gl);\n"+anchor,1)

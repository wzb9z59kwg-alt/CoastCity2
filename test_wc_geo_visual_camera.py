"""Verify actual generated full/Peaceful renderer integration, JS syntax, and isolated visual-only call sites."""
import re, subprocess, tempfile
from pathlib import Path
import server

def main():
    full,peace=server.HTML,server.PEACEFUL_HTML
    assert full.count(b'const c=wcGeoPresentationFrame(camera());wcOriginalEye=c.e;')==1
    assert b'wcGeoPresentationFrame' not in peace
    assert b'window.wcGeoShotCamera' not in peace
    assert full.count(b'cam=window.wcGeoShotCamera?.()||camera(),f=norm(sub(cam.t,cam.e))')==4
    assert b'cam=camera(),f=norm(sub(cam.t,cam.e)),r=norm(cross(f,[0,1,0])),u=cross(r,f),dir=norm(f.map((v,i)=>v+u[i]*cam.off*Math.tan(cam.fov*PI/360)))' not in full
    assert b'camera=function(){if(!activated||roomAt)return oldCamera();' in full
    assert b'const ride=geoRideDriver(),p=car||ride||player,rad=car||ride?7.4:4.15' in full
    for n,body in [('main',full),('peace',peace)]:
        scripts=re.findall(rb'<script(?:\s[^>]*)?>(.*?)</script>',body,re.S)
        with tempfile.TemporaryDirectory() as d:
            for i,s in enumerate(scripts):
                f=Path(d)/f'{n}-{i}.js';f.write_bytes(s)
                r=subprocess.run(['node','--check',str(f)],capture_output=True);assert r.returncode==0,(n,i,r.stderr.decode())
    subprocess.run(['node',str(Path(__file__).with_suffix('.cjs'))],check=True)
    print('PASS actual generated full crosshair-aligned shot view and unchanged Peaceful camera; all inline scripts parse')
if __name__=='__main__':main()

"""One camera mode state for Classic and Geographic rendering; existing V/B/button bindings."""
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Camera cycle anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'let firstPerson=false;\ncamera=function(){const base=oldCam();',b'''let firstPerson=false;
// Also used by the geographic renderer; no separate V/B camera state.
window.wcCameraMode=()=>mode;
window.wcCameraFirstPerson=v=>{firstPerson=!!v;};
camera=function(){const base=oldCam();''')
    one(b"if(k==='v'){e.preventDefault();setMode(mode+1);}",b"if(k==='v'){if(e.ctrlKey||e.altKey||e.metaKey||!active()||ccChatOpen||document.activeElement?.isContentEditable||e.target?.isContentEditable)return;e.preventDefault();e.stopImmediatePropagation();setMode(mode+1);}")
    one(b'if(e.repeat)return;if(k===\'v\')',b"if(e.repeat){if(k==='v')e.preventDefault();return;}if(k==='v')")
    one(b'const oldCamera=camera;camera=function(){if(!activated||roomAt)return oldCamera();',b'''// Geographic view uses the same five modes as the original camera button.
function wcGeoCameraCycle(base,p,ride,h,a,k){
 const mode=window.wcCameraMode?.()||0,vehicle=!!(car||ride);
 window.wcCameraFirstPerson?.(false);
 if(!mode||scene!=='play')return base;
 if(mode===3){
  const pos=vehicle?carLightPoint(p,ride?.38:-.38,.36):p;
  const eye=[pos.x,h+(vehicle?.09:.34),pos.z],tilt=k-(vehicle?.30:.20),f=[Math.sin(a)*Math.cos(tilt),-Math.sin(tilt),Math.cos(a)*Math.cos(tilt)];
  window.wcCameraFirstPerson?.(true);
  return {e:eye,t:eye.map((v,i)=>v+20*f[i]),fov:72,off:0};
 }
 const rad=mode===1?(vehicle?10.4:6.4):mode===2?(vehicle?4.6:2.55):(vehicle?10:7),angle=mode===4?a+.8+Math.sin(clock*.16)*1.1:a;
 const target=[p.x,h,p.z],end=[p.x-Math.sin(angle)*Math.cos(k)*rad,h+(mode===4?(vehicle?3.5:2.5):Math.sin(k)*rad),p.z-Math.cos(angle)*Math.cos(k)*rad];
 const rows=wcGeoStaticPlayerCandidates(p.x,p.z,rad+.4);
 const clear=(x,y,z)=>{if(!within(x,z)||!need(x,z)||y<heightAt(x,z)+.24)return false;for(const f of rows){const b=f.b;if(!b||x<b[0]-.16||x>b[2]+.16||z<b[1]-.16||z>b[3]+.16)continue;if(Number.isFinite(f.h)&&y>heightAt(x,z)+(Number(f.base)||0)+f.h+.18)continue;if(wcGeoStaticPlayerSeparation(f,x,z)<.16)return false;}return true;};
 let safe=0;const steps=Math.ceil(rad/.18);
 for(let i=1;i<=steps;i++){const t=i/steps;if(!clear(...target.map((v,j)=>v+(end[j]-v)*t)))break;safe=t;}
 if(safe*rad<.75)return base;
 return {e:target.map((v,i)=>v+(end[i]-v)*safe),t:target,fov:mode===4?57:base.fov,off:mode===4?0:base.off};
}
const oldCamera=camera;camera=function(){if(!activated||roomAt)return oldCamera();''')
    one(b'return {e:[p.x-Math.sin(a)*Math.cos(k)*rad,h+Math.sin(k)*rad,p.z-Math.cos(a)*Math.cos(k)*rad],t:[p.x,h,p.z],fov:car?62:57,off:.24};};',b'return wcGeoCameraCycle({e:[p.x-Math.sin(a)*Math.cos(k)*rad,h+Math.sin(k)*rad,p.z-Math.cos(a)*Math.cos(k)*rad],t:[p.x,h,p.z],fov:car?62:57,off:.24},p,ride,h,a,k);};')
    # The existing visual shoulder blend must not move away from the explicit first-person view.
    if b'const scope=activated&&!roomAt&&scene===' in source:
        one(b"const scope=activated&&!roomAt&&scene==='play'",b"const scope=window.wcCameraMode?.()!==3&&activated&&!roomAt&&scene==='play'")
    return source

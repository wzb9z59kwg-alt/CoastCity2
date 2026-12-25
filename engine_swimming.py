"""Coast City 9.4 swimming and shared arcade blast effects."""


def apply_swimming_patches(HTML: bytes) -> bytes:
    """Apply the original compatibility stage in order."""
    # Coast City 9.4 swimming and shared arcade blast effects.
    for _old, _new, _count in [
        ("if(clearWalk(p.x+dx,p.z))p.x+=dx;if(clearWalk(p.x,p.z+dz))p.z+=dz", "if(cc94Walkable(p,p.x+dx,p.z))p.x+=dx;if(cc94Walkable(p,p.x,p.z+dz))p.z+=dz", 1),
        ("if(vehicleEntry&&(p===player||p===vehicleEntry.driver)){", "if(cc94Swim(p)){cc94DrawSwim(p,model,bodyScale,phase);return;}if(vehicleEntry&&(p===player||p===vehicleEntry.driver)){", 1),
        ("if(!car&&!outside)draw(shadowModel,p.x,0,p.z,0,white,[.42,1,.46]);", "if(!car&&!outside&&!cc94Swim(player))draw(shadowModel,p.x,0,p.z,0,white,[.42,1,.46]);", 1),
        ("if(!active()||mpDead||car||roomAt||shot>0||wheelOpen||doorFireBlocked()||typeof ccPeaceTakePhoto!=='undefined')return;", "if(!active()||mpDead||car||roomAt||cc94Swim(player)||shot>0||wheelOpen||doorFireBlocked()||typeof ccPeaceTakePhoto!=='undefined')return;", 1),
        ("for(const c of cars)if(!c.cc93Wreck&&D(c,g)<6){const amount=38*(1-D(c,g)/7);c.damage=clamp((c.damage||0)+amount,0,100);c.panelDamage=c.panelDamage||[0,0,0,0];c.panelDamage[0]=clamp(c.panelDamage[0]+amount,0,100);cc89CarHit(c,amount,0);}for(const p of people)if(p.hp>0&&D(p,g)<5)npcHit(p,10);", "cc94BlastImpact(g,true);", 1),
        ("if(d.owner!==onlineSession.slot&&(d.age||0)<3&&typeof ccPeaceTakePhoto==='undefined')cc93Blast(d.x,d.z,.75);", "if(d.owner!==onlineSession.slot&&(d.age||0)<3&&typeof ccPeaceTakePhoto==='undefined'){cc93Blast(d.x,d.z,.75);cc94BlastImpact(d,false);}", 1),
        ("a:c.a,wet:!!c.cc93Wet});", "a:c.a,wet:!!c.cc93Wet,launched:!!c.cc94Launched});", 1),
        ("c.cc93Wet=!!d.wet;c.cc93WreckAt=performance.now()-(d.age||0)*1000;", "c.cc93Wet=!!d.wet;c.cc94Launched=!!d.launched;c.cc93WreckAt=performance.now()-(d.age||0)*1000;", 1),
        ("(o.airY||0)-(o.cc93Wet?.22:0)", "(o.airY||0)-(o.cc93Wet?.22:0)+cc94Lift(o)", 1),
        ("Coast City OneWorld 9.3 – 3D-Open-World-Spiel", "Coast City OneWorld 9.4 – 3D-Open-World-Spiel", 1),
        ("requestAnimationFrame(frame);\n</script>", "\n/* 9.4 swimming and shared arcade blast reactions. */\nfunction cc94Swim(p){return !!p&&!roomAt&&!outdoor&&!p.dead&&!((p===player)?car||mpDead:p.car||p.seat!=='foot')&&(p===player||!!p.slot)&&!cc93Land(p.x,p.z);}\nfunction cc94Walkable(p,x,z){if(p===player&&!roomAt&&!car&&!outdoor&&!cc93Land(x,z))return Math.abs(x)<800&&Math.abs(z)<850;return clearWalk(x,z);}\nfunction cc94DrawSwim(p,model,scale,phase){const t=performance.now()/1000,stroke=(p===player?Math.min(1,(p.walkSpeed||0)/2.8):Math.min(1,p.humanGait||.6)),f=t*5;\n draw(model,p.x,-.12+Math.sin(f*2)*.025,p.z,p.a,white,scale,0,[phase,0,.92,1],[.12,.22,.85+Math.sin(f)*stroke*.65,.35+Math.cos(f)*stroke*.15],0);\n if(stroke>.08){for(let i=0;i<3;i++){let d=.25+i*.28,off=Math.sin(f+i)*.33;draw(shadowModel,p.x-Math.sin(p.a)*d+Math.cos(p.a)*off,.01,p.z-Math.cos(p.a)*d-Math.sin(p.a)*off,0,[.72,.92,1],[.26+i*.12,.05,.13]);}}\n}\nfunction cc94BlastImpact(g,local){\n if(typeof ccPeaceTakePhoto!=='undefined')return;\n if(roomAt||scene!=='play')return;\n const owns=c=>!onlineSession||c===car&&!mpPassenger||p2pHost&&c.mode!=='remote';\n for(const c of cars){if(c.cc93Wreck||!owns(c)||D(c,g)>7)continue;\n c.cc94Launched=true;cc93Start(c);cc93Finish(c);}\n if(!mpDead&&D(actor(),g)<6){hp=0;mpDown();}\n if(local)for(const p of people)if(p.hp>0&&D(p,g)<5)npcHit(p,10);\n}\nfunction cc94Lift(c){if(!c.cc94Launched||c.cc93Wreck!==2)return 0;let t=(performance.now()-c.cc93WreckAt)/1000;return t>=0&&t<1.6?Math.sin(t/1.6*Math.PI)*4.8:0;}\nfunction cc94Roll(c){let t=(performance.now()-(c.cc93WreckAt||0))/1000;return c.cc94Launched&&c.cc93Wreck===2&&t>=0&&t<1.6?Math.sin(t/1.6*Math.PI)*1.45:0;}\nconst cc94Walk=gameWalk;gameWalk=function(p,dx,dz,dt,desired){if(cc94Swim(p)){desired=Math.min(desired,2.8);jump=jv=0;aim=false;input.fire=false;}return cc94Walk(p,dx,dz,dt,desired);};\nconst cc94Cam=camera;camera=function(){const c=cc94Cam();if(scene==='play'&&cc94Swim(player)){return {...c,e:[c.e[0],Math.max(.45,c.e[1]-.65),c.e[2]],t:[c.t[0],Math.max(.12,c.t[1]-.85),c.t[2]]};}return c;};\nconst cc94Shoot=shoot;shoot=function(){if(cc94Swim(player)){return;}return cc94Shoot();};\nconst cc94HUD=hud;hud=function(){cc94HUD();if(cc94Swim(player)){const s=$('speed');if(s)s.textContent='SCHWIMMEN';const b=$('brake');if(b)b.style.display='none';const a=$('aim');if(a)a.style.display='none';const w=$('weapons');if(w)w.style.display='none';}};\n\nrequestAnimationFrame(frame);\n</script>", 1),
    ]:
        _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
        if HTML.count(_old) != _count: raise RuntimeError('9.4 patch mismatch: '+repr(_old[:100]))
        HTML=HTML.replace(_old,_new,_count)

    # 9.4 wreck animation correction.
    for _old, _new, _count in [
        ("(o.airRoll||0)+(o.airborne||o.loop?0:st.r));", "(o.airRoll||0)+(o.airborne||o.loop?0:st.r)+cc94Roll(o));", 1),
        ("function cc93ApplyWreck(c,d){if(!d||c.cc93Local)return;c.cc93Wreck=d.phase;", "function cc93ApplyWreck(c,d){if(!d||c.cc93Local)return;if(c.cc93Wreck===d.phase){c.damage=100;c.v=0;c.x=d.x;c.z=d.z;c.a=d.a;c.cc88=null;return;}c.cc93Wreck=d.phase;", 1),
    ]:
        _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
        if HTML.count(_old) != _count: raise RuntimeError('9.4 wreck patch mismatch: '+repr(_old[:100]))
        HTML=HTML.replace(_old,_new,_count)
    return HTML

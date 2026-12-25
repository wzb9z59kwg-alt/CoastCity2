"""Early legacy IV compatibility patches, in their original order."""


def apply_iv_bootstrap(HTML: bytes) -> bytes:
    """Apply wheel geometry and player HP migration; fail on mismatches."""
    # IV wheel geometry, before legacy vehicle damage patches.
    for _ivwheel_a, _ivwheel_b in [
        ("function carMesh(suv,levels=null,entryOpen=false){", "// IV: layered wheel rim, machined lip, tapered spokes and hub bolts.\nfunction ccIVRim(b,side,z,suv){\n const y=.355, silver=[.63,.66,.69], edge=[.81,.83,.85], dark=[.12,.14,.16], steel=[.31,.33,.35], n=24;\n const point=(x,r,a)=>[side*x,y+r*Math.cos(a),z+r*Math.sin(a)];\n function face(a,c,d,e,col){if(side>0)b.quad(a,c,d,e,col);else b.quad(e,d,c,a,col);}\n function ring(x,ri,ro,col){for(let i=0;i<n;i++){const a=i*TAU/n,c=(i+1)*TAU/n;face(point(x,ro,a),point(x,ro,c),point(x,ri,c),point(x,ri,a),col);}}\n ring(1.115,.025,.225,dark);\n ring(1.129,.085,.202,steel);\n ring(1.141,.212,.246,silver);\n ring(1.147,.233,.246,edge);\n const spokes=suv?6:8;\n for(let i=0;i<spokes;i++){const a=i*TAU/spokes;\n  face(point(1.145,.061,a-.24),point(1.145,.221,a-.065),point(1.145,.221,a+.065),point(1.145,.061,a+.24),silver);\n }\n ring(1.151,.025,.078,silver);\n ring(1.155,.0,.029,edge);\n for(let i=0;i<5;i++){const a=i*TAU/5;\n  face(point(1.158,.048,a-.12),point(1.158,.061,a-.10),point(1.158,.061,a+.10),point(1.158,.048,a+.12),dark);\n }\n // Fine sidewall rings remain inside the original tire outline.\n ring(1.098,.267,.270,[.075,.079,.084]);ring(1.085,.298,.301,[.065,.070,.075]);\n}\nfunction carMesh(suv,levels=null,entryOpen=false){"),
        ("b.ell(side*1.10,.355,z,.028,.245,.245,chrome,16,6);b.ell(side*1.13,.355,z,.012,.17,.17,black,14,5);for(let k=0;k<6;k++){let a=k*TAU/6,dy=Math.cos(a),dz=Math.sin(a),ty=-dz*.026,tz=dy*.026;let X=side*1.145;b.quad([X,.355+dy*.05+ty,z+dz*.05+tz],[X,.355+dy*.21+ty,z+dz*.21+tz],[X,.355+dy*.21-ty,z+dz*.21-tz],[X,.355+dy*.05-ty,z+dz*.05-tz],chrome);}b.ell(side*1.15,.355,z,.019,.062,.062,chrome,10,5);", "ccIVRim(b,side,z,suv);"),
    ]:
        _ivwheel_a, _ivwheel_b = _ivwheel_a.encode('utf-8'), _ivwheel_b.encode('utf-8')
        if HTML.count(_ivwheel_a)!=1: raise RuntimeError('IV wheel patch mismatch: '+repr(_ivwheel_a[:100]))
        HTML=HTML.replace(_ivwheel_a,_ivwheel_b,1)

    # IV player HP: migrate legacy saves by fraction; preserve NPC and vehicle limits.
    for _hp_old, _hp_new, _hp_count in [
        ("hp=100", "hp=500", 5),
        ("hp=Math.min(100", "hp=Math.min(500", 9),
        ("hp>=100", "hp>=500", 1),
        ("hp=clamp(d.hp,1,100)", "hp=ccIVRestoreHP(d)", 1),
        ("s.hp=clamp(Number(d.hp)||0,0,100)", "s.hp=clamp(Number(d.hp)||0,0,500)", 1),
        ("hp+' / 100 HP'", "hp+' / 500 HP'", 1),
        ("style.width=hp+'%'", "style.width=(hp/5)+'%'", 1),
        ("limit(finite(hp),0,100)", "limit(finite(hp)/5,0,100)", 1),
        ("Ausgeruht · 100 HP", "Ausgeruht · 500 HP", 1),
        ("story,cash,hp,clock,wanted,cool,campaign:", "story,cash,hp,hpMax:500,clock,wanted,cool,campaign:", 1),
        ("function releaseRestore(d){", "function ccIVRestoreHP(d){const modern=d?.hpMax===500;const v=Number.isFinite(d?.hp)?d.hp:(modern?500:100);return Math.max(1,Math.min(500,modern?v:v*5));}\nfunction releaseRestore(d){", 1),
    ]:
        _hp_old, _hp_new = _hp_old.encode('utf-8'), _hp_new.encode('utf-8')
        if HTML.count(_hp_old) != _hp_count: raise RuntimeError('IV player HP patch mismatch: '+repr(_hp_old))
        HTML=HTML.replace(_hp_old,_hp_new)
    return HTML

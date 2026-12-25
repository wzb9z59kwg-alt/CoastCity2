"""Coast City 9.8 keep quick settings open."""


def apply_quick_settings_patches(HTML: bytes) -> bytes:
    """Apply the original compatibility stage in order."""
    # Coast City 9.8 keep quick settings open.
    for _old, _new, _count in [
        ("function add(label,id,fn){const source=id?el(id):null;if(id&&!source)return;const b=document.createElement('button');b.type='button';b.textContent=label||source.textContent.trim();b.onclick=()=>{close();if(fn)fn();else source.click();};list.append(b);}", "let menuAction=false;\n const inlineIds=new Set(['cc7cam','camera','cc7pace','quickHorn','quickLeft','quickRight','quickLights','quickHazard','quickBrake','radio','recover']);\n function redrawMenu(){if(menu.hidden)return;const root=menu.querySelector('article'),pos=root.scrollTop;list.replaceChildren();fill();root.scrollTop=pos;}\n function add(label,id,fn){const source=id?el(id):null;if(id&&!source)return;const b=document.createElement('button');b.type='button';b.textContent=label||source.textContent.trim();const pressed=source?.getAttribute('aria-pressed');if(pressed!==null&&pressed!==undefined){b.setAttribute('aria-pressed',pressed);b.classList.toggle('on',pressed==='true');}\n  const keep=inlineIds.has(id)||fn===cc78Gyro.toggle||fn===cc78Gyro.calibrate;\n  b.onclick=e=>{e.stopPropagation();if(!keep){close();if(fn)fn();else source.click();return;}\n   menuAction=true;try{const result=fn?fn():source.click();if(result&&typeof result.then==='function')result.then(redrawMenu,redrawMenu);}finally{menuAction=false;}\n   redrawMenu();requestAnimationFrame(redrawMenu);\n  };list.append(b);}\n", 1),
        ("const originalActive=active;active=function(){return menu.hidden&&originalActive();};", "const originalActive=active;active=function(){return (menu.hidden||menuAction)&&originalActive();};", 1),
        ("more.onclick=show;el('cc76close').onclick=close;", "more.onclick=()=>{if(menu.hidden)show();else close();};el('cc76close').onclick=close;", 1),
        ("const list=el('cc76items');", "const list=el('cc76items');const cc98style=document.createElement('style');cc98style.textContent='#cc76items button[aria-pressed=true]{background:#365c50!important;border-color:#95d4b8!important}';document.head.append(cc98style);", 1),
        ("Coast City OneWorld 9.7 – 3D-Open-World-Spiel", "Coast City OneWorld 9.8 – 3D-Open-World-Spiel", 1),
    ]:
        _old, _new = _old.encode('utf-8'), _new.encode('utf-8')
        if HTML.count(_old) != _count: raise RuntimeError('9.8 menu patch mismatch: '+repr(_old[:100]))
        HTML=HTML.replace(_old,_new,_count)
    return HTML

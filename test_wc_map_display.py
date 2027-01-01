"""Actual generated main/peace HUD projection and source map geometry tests."""
import json,re,subprocess
from pathlib import Path
import server,wc_new_city_tiles as source
def generated(s):
    # The classic runtime is live-split; test base and generated module source as shipped.
    for name in ('ivBase_ccIVMiniProject','ivBase_ccIVMiniInfo'):
        start=s.index('function '+name+'(')
        end=s.index('\n}',start)+2
        yield s[start:end]
for html in (server.HTML,server.PEACEFUL_HTML):
    s=html.decode()
    code='\n'.join(generated(s))+'''
const assert=require('node:assert/strict'),N=[0,Math.PI/2,Math.PI,Math.PI*1.5],expected=[[0,-10],[-10,0],[0,10],[10,0]];
for(let i=0;i<4;i++){const a=N[i],q=ivBase_ccIVMiniProject(0,10,0,{x:0,z:0},a,1,240,160);assert(Math.abs(q[0]-120-expected[i][0])<1e-8);assert(Math.abs(q[1]-80-expected[i][1])<1e-8);const f=ivBase_ccIVMiniProject(Math.sin(a)*10,Math.cos(a)*10,0,{x:0,z:0},a,1,240,160);assert(Math.abs(f[0]-120)<1e-8);assert(Math.abs(f[1]-70)<1e-8);const calls=[],g=new Proxy({},{get:(o,k)=>typeof o[k]==='undefined'?((...a)=>calls.push([k,...a])):o[k],set:(o,k,v)=>(o[k]=v,true)});ivBase_ccIVMiniInfo(g,240,160,a,null,0);const mark=calls.find(c=>c[0]==='fillText'&&c[1]==='N');const north=[[120,15],[15,80],[120,145],[225,80]][i];assert(Math.abs(mark[2]-north[0])<1e-8);assert(Math.abs(mark[3]-north[1])<1e-8);}
console.log('generated Classic cardinal projections, forward and north edge passed');
'''
    subprocess.run(['node','-e',code],check=True)
    assert 'g.rotate(Math.PI+heading)' in s and 'wcMapDisplay.point(x,z,center,heading,k,W,H,rotating)' in s
    assert 'if(mini||!wcNewCity||!wcMapDisplay.paint' in s
w=source.world();d=w.meta()['overviewMap'];assert len(d['roads'])==len(w.segments)==1341;assert len(d['buildings'])==len(w.layout['lots'])==1260;assert d['land'][0]==w.layout['land'];assert len(d['land'])==3
print('actual exact coast polygons/roads/lots', [len(p) for p in d['land']],len(d['roads']),len(d['buildings']))
subprocess.run(['node',str(Path(__file__).with_name('test_wc_map_display.cjs'))],check=True)

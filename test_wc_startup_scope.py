"""Regression for startup street-night scope and boot-only character menu."""
import re
import subprocess
import unittest
import server

_NODE = r"""
const acorn=require('internal/deps/acorn/acorn/dist/acorn'),assert=require('assert'),vm=require('vm');
const src=require('fs').readFileSync(0,'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
const outer=ast.body.filter(n=>n.type==='FunctionDeclaration');
const helper=outer.filter(n=>n.id.name==='wcLocalStreetNight');
assert.equal(helper.length,1,'night schedule must be visible to Classic first render');
const smooth=outer.find(n=>n.id.name==='smoothstepReal');assert(smooth);
let calls=[];
function visit(n,scope=[]){
 if(!n||typeof n!=='object')return;
 if(n.type==='FunctionDeclaration' && n.id.name==='wcLocalStreetNight')assert.equal(scope.length,0);
 if(n.type==='CallExpression'&&n.callee.type==='MemberExpression'&&n.callee.property.name==='uniform1f'&&
    n.arguments[0]?.property?.name==='wcStreetNight'&&src.slice(n.start,n.end).includes('wcLocalStreetNight'))
  calls.push([src.slice(n.start,n.end),scope]);
 if(/Function/.test(n.type||'')||n.type==='ArrowFunctionExpression')scope=[...scope,n.id?.name||n.type];
 for(const v of Object.values(n)){
  if(Array.isArray(v))v.forEach(x=>visit(x,scope));else if(v&&typeof v==='object')visit(v,scope);
 }
}
visit(ast);assert.equal(calls.length,2);
const classic=calls.find(c=>c[1].length===1&&c[1][0]==='render');assert(classic,'Classic renderer actual call');
assert(calls.find(c=>c!==classic),'Geo renderer actual call');
const c={U:{wcStreetNight:1},gl:{uniform1f:(id,x)=>{c.value=x}},clamp:(v,a,b)=>Math.max(a,Math.min(v,b))};
vm.createContext(c);
vm.runInContext(src.slice(smooth.start,smooth.end)+'\n'+src.slice(helper[0].start,helper[0].end),c);
for(let hour=0;hour<24;hour+=.25){
 const t=(v,a,b)=>{const x=Math.max(0,Math.min(1,(v-a)/(b-a)));return x*x*(3-2*x)};
 const expected=hour<12?1-t(hour,5.5,7.3):t(hour,17.5,19.5);
 Object.assign(c,{inside:false,day:.35,lighting:{hour},light:{hour,level:.35}});
 for(const [call,scope] of calls){
  vm.runInContext(call,c);assert(Math.abs(c.value-expected)<1e-12,scope.join('/'));
 }
 c.inside=true;vm.runInContext(classic[0],c);assert.equal(c.value,0);
}
console.log('actual Classic/geographic render scope + 288 uniform calls PASS');
"""

class StartupScope(unittest.TestCase):
 def test_actual_generated_renderer_scope(self):
  for mode,source in (('main',server.HTML),('peace',server.PEACEFUL_HTML)):
   with self.subTest(mode=mode):
    js=max(re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',source,re.S),key=len)
    subprocess.run(['node','--expose-internals','-e',_NODE],input=js,check=True)
 def test_character_selection_only_main_menu(self):
  for mode,source in (('main',server.HTML),('peace',server.PEACEFUL_HTML),('start',server.START_HTML)):
   with self.subTest(mode=mode):
    s=source.decode()
    self.assertNotIn('id="wcQuickMainCharacters"',s)
    index=s.index('id="wcMainCharacters"')
    self.assertLess(s.index('id="menu"'),index)
    self.assertLess(index,s.index('id="releaseContinue"',index))
    for name in ('MICHAEL','NIKO','CLAUDE'):
     self.assertIn(name,s[index:s.index('id="releaseContinue"',index)])
  self.assertIn(b'id="ccQuickMenu"',server.START_HTML)
  self.assertIn(b'id="ccQuickJoin"',server.START_HTML)

if __name__=='__main__':unittest.main()

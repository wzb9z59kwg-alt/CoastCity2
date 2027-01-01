"""Compile the actual runtime-injected material shader in Chromium WebGL1+2.

The base GLSL alone omits JavaScript's CC50 material replacement; this test
runs that exact injection and the exact cc44 GLSL adapter before compile/link.
Run: CHROMIUM_EXECUTABLE=/path/to/chromium python -B test_wc_dynamic_shader_browser.py
"""
import os,re,json
from playwright.sync_api import sync_playwright
import server

def payload(data):
    s=data.decode()
    vs=re.search(r'(?:let|const) vs=`(.*?)`;',s,re.S).group(1)
    fs=re.search(r'(?:let|const) fs=`(.*?)`;',s,re.S).group(1)
    a=s.index('const cc50BaseFS=fs;')
    b=s.index('function cc44ShaderSource(',a)
    c=s.index('function cc44ChooseContext(',b)
    hook=s[a:b];transform=s[b:c]
    assert 'fs=fs.replace(' in hook and 'float wcWetPatch=' in hook
    assert 'float patch=' not in hook
    return dict(vs=vs,fs=fs,hook=hook,transform=transform)

CHECK="""({vs,fs,hook,transform})=>{
 const actual=Function('fs',hook+';return fs;')(fs);
 const adapt=Function(transform+';return cc44ShaderSource;')();
 if(actual===fs||!actual.includes('float wcWetPatch=')||/\\bfloat\\s+patch\\b/.test(actual))throw Error('runtime material injection not active');
 const old=actual.replace(/\\bwcWetPatch\\b/g,'patch'),out=[];
 for(const kind of ['webgl','webgl2']){
  const cv=document.createElement('canvas');cv.width=cv.height=2;
  const g=cv.getContext(kind,{alpha:false,antialias:true,depth:true});if(!g)throw Error(kind+' unavailable');
  const modern=kind==='webgl2';
  for(const [label,source] of [['legacy',fs],['microfacet',actual],['oldReserved',old]]){
   const shaders=[g.createShader(g.VERTEX_SHADER),g.createShader(g.FRAGMENT_SHADER)];
   g.shaderSource(shaders[0],adapt(vs,false,modern,true));g.shaderSource(shaders[1],adapt(source,true,modern,true));
   for(const sh of shaders)g.compileShader(sh);
   const v=g.getShaderParameter(shaders[0],g.COMPILE_STATUS),f=g.getShaderParameter(shaders[1],g.COMPILE_STATUS),logs=shaders.map(sh=>g.getShaderInfoLog(sh)||'');
   let linked=false;if(v&&f){const p=g.createProgram();for(const sh of shaders)g.attachShader(p,sh);g.linkProgram(p);linked=!!g.getProgramParameter(p,g.LINK_STATUS);if(!linked)logs.push(g.getProgramInfoLog(p)||'');g.deleteProgram(p);}
   for(const sh of shaders)g.deleteShader(sh);
   if(label!=='oldReserved'&&(!v||!f||!linked))throw Error(kind+' '+label+' '+logs.join(' '));
   if(label==='oldReserved'&&modern&&(f||!logs.join(' ').includes('patch')))throw Error('old WebGL2 reserved failure not reproduced '+logs.join(' '));
   out.push({kind,label,vertex:!!v,fragment:!!f,linked,log:label==='oldReserved'?logs.join(' ').slice(0,200):''});
  }
  g.getExtension('WEBGL_lose_context')?.loseContext();
 }
 return out;
}"""
with sync_playwright() as pw:
    options=dict(headless=True,args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
    if os.environ.get('CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['CHROMIUM_EXECUTABLE']
    browser=pw.chromium.launch(**options)
    try:
        for name,data in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
            p=browser.new_page();rows=p.evaluate(CHECK,payload(data));p.close()
            print(name,json.dumps(rows),flush=True)
    finally:browser.close()

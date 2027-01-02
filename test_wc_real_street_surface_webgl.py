"""Compile/link actual emitted WebGL1 and WebGL2 shader including late runtime material injection."""
import re,asyncio,os
from pathlib import Path
from playwright.async_api import async_playwright
import server
sources=[]
for name,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 inject=re.search(r'fs=fs\.replace\([^\n]*',text).group(0)
 helper=text[text.index('function cc44ShaderSource('):text.index('function cc44ChooseContext(')]
 # Execute generated runtime injection and the exact generated shader modernizer.
 sources.append(dict(name=name,vs=vs,fs=fs,inject=inject,helper=helper))
async def main():
 async with async_playwright() as pw:
  args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking','--mute-audio']
  if os.environ.get('WC_QA_SINGLE_PROCESS')=='1':args+=['--single-process','--no-zygote']
  b=await pw.chromium.launch(executable_path=os.environ.get('WC_QA_CHROME') or None,headless=True,args=args)
  try:
   page=await b.new_page(viewport={'width':2,'height':2})
   for src in sources:
    out=await page.evaluate(r"""({vs,fs,inject,helper})=>{
     const build=new Function('vs','fs',inject+'\n'+helper+'\nreturn [vs,fs,cc44ShaderSource]');const [v,f,transform]=build(vs,fs);const out=[];
     for(const modern of [false,true]){
      const c=document.createElement('canvas');c.width=c.height=2;
      const gl=c.getContext(modern?'webgl2':'webgl');
      if(!gl){out.push({modern,ok:false,error:'context unavailable'});continue;}
      const shaders=[gl.VERTEX_SHADER,gl.FRAGMENT_SHADER].map((t,i)=>{const a=gl.createShader(t);gl.shaderSource(a,transform(i?f:v,!!i,modern,true));gl.compileShader(a);return a});
      const p=gl.createProgram();for(const a of shaders)gl.attachShader(p,a);gl.linkProgram(p);
      const ok=shaders.every(a=>gl.getShaderParameter(a,gl.COMPILE_STATUS))&&gl.getProgramParameter(p,gl.LINK_STATUS);
      out.push({modern,ok,error:shaders.map(a=>gl.getShaderInfoLog(a)).join(' ')+(gl.getProgramInfoLog(p)||'')});
      for(const a of shaders)gl.deleteShader(a);gl.deleteProgram(p);gl.getExtension('WEBGL_lose_context')?.loseContext();
     }return out
    }""",src)
    print(src['name'],out,flush=True);assert all(x['ok'] for x in out),out
  finally:await b.close()
asyncio.run(main())

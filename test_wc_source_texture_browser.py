"""Real 2x2 WebGL1 and WebGL2 source-atlas pixel test. No gameplay FPS assertion.
Run: CHROMIUM_EXECUTABLE=/path/to/chromium python -B test_wc_source_texture_browser.py
"""
import os,json
from playwright.sync_api import sync_playwright
from pathlib import Path
source=Path(__file__).with_name('wc_gl_state.js').read_text()
script="""source=>{
 const result=[];
 for(const kind of ['webgl','webgl2']){
  const cv=document.createElement('canvas');cv.width=cv.height=2;
  const g=cv.getContext(kind,{preserveDrawingBuffer:true});if(!g)throw Error(kind);
  const oldBind=g.bindTexture.bind(g),oldActive=g.activeTexture.bind(g),nativeGet=g.getParameter.bind(g);let binds=0,active=0;
  g.bindTexture=(...a)=>{binds++;return oldBind(...a)};g.activeTexture=(...a)=>{active++;return oldActive(...a)};
  const api=Function(source+';return {install:wcInstallGLStateCache,bind:wcBindSourceTexture}')();if(!api.install(g))throw Error('cache install');
  const vs=g.createShader(g.VERTEX_SHADER),fs=g.createShader(g.FRAGMENT_SHADER),p=g.createProgram();
  const modern=kind==='webgl2';
  g.shaderSource(vs,modern?'#version 300 es\\nin vec2 pt; void main(){gl_Position=vec4(pt,0,1);}':'attribute vec2 pt; void main(){gl_Position=vec4(pt,0,1);}');
  g.shaderSource(fs,modern?'#version 300 es\\nprecision mediump float;uniform sampler2D tex;out vec4 outColor;void main(){outColor=texture(tex,vec2(.5));}':'precision mediump float;uniform sampler2D tex;void main(){gl_FragColor=texture2D(tex,vec2(.5));}');
  for(const s of [vs,fs]){g.compileShader(s);if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s));g.attachShader(p,s);}
  g.linkProgram(p);if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));g.useProgram(p);
  const b=g.createBuffer(),a=g.getAttribLocation(p,'pt');g.bindBuffer(g.ARRAY_BUFFER,b);g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);g.enableVertexAttribArray(a);g.vertexAttribPointer(a,2,g.FLOAT,false,0,0);
  const loc=g.getUniformLocation(p,'tex'),mk=(color,slot)=>{const t=g.createTexture();g.activeTexture(g.TEXTURE0+slot);g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,g.RGBA,1,1,0,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array(color));g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);g.activeTexture(g.TEXTURE0);return t;};
  const green=[12,231,55,255],blue=[44,71,218,255],red=[222,9,39,255],leaf=mk(green,7),human=mk(blue,6),post=mk(red,3);
  const pixel=(slot,c)=>{g.uniform1i(loc,slot);g.drawArrays(g.TRIANGLES,0,3);const x=new Uint8Array(4);g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,x);if(x.some((v,i)=>Math.abs(v-c[i])>1))throw Error(kind+' pixel '+[...x]+' != '+c);if(g.getError()!==g.NO_ERROR)throw Error('native GL error');};
  const initial=[active,binds];for(let i=0;i<100;i++){api.bind(g,6,human,g.TEXTURE0);api.bind(g,7,leaf);pixel(6,blue);pixel(7,green);}
  if(active!==initial[0]||binds!==initial[1])throw Error('resident setters not removed');
  g.activeTexture(g.TEXTURE0+7);g.bindTexture(g.TEXTURE_2D,post);g.activeTexture(g.TEXTURE0+3);api.bind(g,7,leaf);pixel(7,green);if(nativeGet(g.ACTIVE_TEXTURE)!==g.TEXTURE0+3)throw Error('old unit not restored');
  g.activeTexture(g.TEXTURE0+6);g.bindTexture(g.TEXTURE_2D,post);g.activeTexture(g.TEXTURE0);api.bind(g,6,human,g.TEXTURE0);pixel(6,blue);
  g.deleteTexture(human);const next=mk(red,6);api.bind(g,6,next,g.TEXTURE0);pixel(6,red);
  cv.dispatchEvent(new Event('webglcontextlost'));const before=binds;api.bind(g,6,next,g.TEXTURE0);api.bind(g,6,next,g.TEXTURE0);if(binds!==before+2)throw Error('loss fallback');pixel(6,red);
  result.push({kind,pixels:204,textureSwitchCallsAvoided:400,bindCallsAvoided:200,overwriteDeleteAndLoss:true});
 }
 return result;
}"""
with sync_playwright() as pw:
 options=dict(headless=True,args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
 if os.environ.get('CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['CHROMIUM_EXECUTABLE']
 b=pw.chromium.launch(**options)
 try: print(json.dumps(b.new_page().evaluate(script,source)),flush=True)
 finally:b.close()

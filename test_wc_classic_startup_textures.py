import os,time,threading,functools,http.server,json
from playwright.sync_api import sync_playwright
base=os.path.dirname(os.path.abspath(__file__))
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=base));port=server.server_port;threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ.get('WC_CHROMIUM','/tmp/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking','--single-process','--no-zygote','--mute-audio'])
  p=b.new_page(viewport={'width':320,'height':240});p.goto(f'http://127.0.0.1:{port}/wc_foliage_v4.png',wait_until='domcontentloaded')
  data=p.evaluate("""async()=>{const im=new Image();im.src='/wc_foliage_v4.png';await im.decode();let out=[];
  for(const kind of ['webgl','webgl2']){const canvas=document.createElement('canvas'),gl=canvas.getContext(kind);if(!gl){out.push({kind,unavailable:true});continue}
   const W=im.width,H=im.height;gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);const make=()=>{const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);return t};
   const a=make(),start=performance.now();gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);const direct=performance.now()-start;
   const c=make();gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,W,H,0,gl.RGBA,gl.UNSIGNED_BYTE,null);let times=[];let before=performance.now();for(let y=0;y<H;y+=128){const crop=await createImageBitmap(im,0,y,W,Math.min(128,H-y),{imageOrientation:'none',premultiplyAlpha:'none',colorSpaceConversion:'default'});const x=performance.now();gl.texSubImage2D(gl.TEXTURE_2D,0,0,y,gl.RGBA,gl.UNSIGNED_BYTE,crop);times.push(performance.now()-x);crop.close()}
   const total=performance.now()-before;
   const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);
   function pixels(t){gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('FBO');const b=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,b);return b}
   const A=pixels(a),B=pixels(c);let mismatch=0,max=0;for(let i=0;i<A.length;i++){if(A[i]!==B[i])mismatch++;max=Math.max(max,Math.abs(A[i]-B[i]))}
   out.push({kind,W,H,bytes:A.length,mismatch,max,directMS:direct,rowMax:Math.max(...times),totalMS:total,error:gl.getError()});gl.deleteFramebuffer(f);gl.deleteTexture(a);gl.deleteTexture(c);
  }return out}""")
  print('PIXEL PROOF',json.dumps(data),flush=True);assert any(not x.get('unavailable') for x in data) and all(x.get('mismatch',-1)==0 and x.get('error',-1)==0 for x in data if not x.get('unavailable'))
  b.close()
finally:server.shutdown()

"""Compare exact source-human atlas pixels through the real progressive upload helper."""
import os,threading,functools,http.server,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).parent
SOURCE=(ROOT/'wc_geo_human_atlas_queue.js').read_text()
if os.environ.get('WC_TEST_MIP')=='1':SOURCE=SOURCE.replace('/*WC_HUMAN_MIP_POLICY*/false','/*WC_HUMAN_MIP_POLICY*/true')
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
def run():
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT)));port=server.server_port;threading.Thread(target=server.serve_forever,daemon=True).start()
 try:
  with sync_playwright() as pw:
   b=pw.chromium.launch(executable_path=os.environ.get('WC_CHROMIUM','/tmp/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--single-process','--no-zygote','--mute-audio'])
   p=b.new_page(viewport={'width':320,'height':240});p.goto(f'http://127.0.0.1:{port}/human-v3/80644ac68e8ea2a9.jpg')
   p.evaluate('()=>{window.__atlasTest=(gl)=>{const gpu={gl},BASE="/human-v3/",coldImages=[];let coldImageBusy=false;'+SOURCE+';return {coldImages,step:wcHumanImageStep,direct:wcHumanImageDirect,busy:()=>coldImageBusy}}}')
   data=p.evaluate("""async()=>{const out=[];for(const kind of ['webgl','webgl2']){
    const gl=document.createElement('canvas').getContext(kind);if(!gl)continue;const helper=window.__atlasTest(gl);
    for(const file of ['npc-lod-atlas.png','246bd55e5f92ef67.jpg','5dd9e8040dc3b6ba.png']){
     const im=new Image();im.src='/human-v3/'+file;await im.decode();const direct={},queued={ready:false},job={path:file,t:queued,y:0,texture:null,el:null};helper.coldImages.push(job);
     helper.direct(direct,im);if(!direct.ready)throw Error('direct texture');
     let n=0;while(!queued.ready&&n++<100){await helper.step();if(helper.busy())await new Promise(r=>setTimeout(r,20));if(queued.error)throw queued.error;}if(!queued.ready||helper.coldImages.length)throw Error('queue did not publish');if(direct.width!==im.width||queued.width!==im.width||direct.height!==im.height||queued.height!==im.height)throw Error('source texel dimensions mismatch');
     const W=im.width,H=im.height,f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);
     function pixels(tex){gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('framebuffer');const a=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,a);return a}
     const a=pixels(direct.texture),c=pixels(queued.texture);let mismatch=0;for(let i=0;i<a.length;i++)if(a[i]!==c[i])mismatch++;const error=gl.getError();gl.bindTexture(gl.TEXTURE_2D,direct.texture);const minA=gl.getTexParameter(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER);gl.bindTexture(gl.TEXTURE_2D,queued.texture);const minB=gl.getTexParameter(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER);if(minA!==minB)throw Error('sampler mismatch');let mipMismatch=0;if(kind==='webgl2'&&minA===gl.LINEAR_MIPMAP_LINEAR){const mip=tex=>{gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,1);const v=new Uint8Array(W/2*H/2*4);gl.readPixels(0,0,W/2,H/2,gl.RGBA,gl.UNSIGNED_BYTE,v);return v};const A=mip(direct.texture),B=mip(queued.texture);for(let i=0;i<A.length;i++)if(A[i]!==B[i])mipMismatch++;}out.push({kind,file,W,H,bytes:a.length,mismatch,error:gl.getError(),steps:n,minA,minB,mipMismatch});gl.deleteFramebuffer(f);gl.deleteTexture(direct.texture);gl.deleteTexture(queued.texture);
    }gl.getExtension('WEBGL_lose_context')?.loseContext()
   }return out}""");print(json.dumps(data),flush=True);assert len(data)>=3 and all(not x['mismatch'] and not x['error'] and not x['mipMismatch'] and x['minA']==(9987 if os.environ.get('WC_TEST_MIP')=='1' else 9729) for x in data)
   b.close()
 finally:server.shutdown()
if __name__=='__main__':run()

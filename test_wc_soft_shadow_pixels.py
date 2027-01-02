"""Read pixels from the actual game shadow function; synthetic packed depth map, not gameplay screenshot/FPS."""
import ctypes as C,re,subprocess,math
from pathlib import Path
from PIL import Image
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
W,H=384,96
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,W,0x3056,H,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
old=subprocess.check_output(['git','show','f4354f490cb99b98418af611c574b37f6526bc27:wc_soft_shadows.glsl'],text=True)
new=Path('wc_soft_shadows.glsl').read_text()
tex=U();g('glGenTextures',None,I,C.POINTER(U))(1,C.byref(tex));g('glActiveTexture',None,U)(0x84C0);g('glBindTexture',None,U,U)(0x0DE1,tex.value)
for target,value in [(0x2801,0x2600),(0x2800,0x2600),(0x2802,0x812F),(0x2803,0x812F)]:g('glTexParameteri',None,U,U,I)(0x0DE1,target,value)
def depthbytes(d):
 hi=math.floor(d*255);lo=round((d*255-hi)*255);return bytes((hi,lo,0,255))
def upload(size,depth,diagonal):
 blocked,lite=depthbytes(depth),depthbytes(.8)
 if diagonal:raw=b''.join(blocked*max(0,min(size,size//2+(y-size//2)//2))+lite*(size-max(0,min(size,size//2+(y-size//2)//2))) for y in range(size))
 else:raw=(blocked*(size//2)+lite*(size-size//2))*size
 data=C.create_string_buffer(raw);g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,size,size,0,0x1908,0x1401,data)
def probe(src,size,span,near):
 pre='precision highp float;uniform sampler2D shadowTex;uniform mat4 shadowVP;uniform float ccIVShadowTexel,shadowOn;uniform vec3 sunDirection;float shadowDepth(vec4 t){return dot(t.rg,vec2(1.,1./255.));}\n'
 vs='attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'
 fs=pre+src+f'\nvoid main(){{vec2 xy=(gl_FragCoord.xy/vec2({W}.,{H}.)-.5)*vec2(28.,8.)*ccIVShadowTexel*wcFarShadowSpan;float v=sunVisibility(vec3(xy,.188),vec3(0.,0.,1.));gl_FragColor=vec4(vec3(v),1.);}}'
 pr=g('glCreateProgram',U)()
 for kind,src in ((0x8B31,vs),(0x8B30,fs)):g('glAttachShader',None,U,U)(pr,shader(kind,src))
 g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
 g('glUseProgram',None,U)(pr);loc=lambda n:g('glGetUniformLocation',I,U,S)(pr,n.encode())
 u1=lambda n,v:g('glUniform1f',None,I,F)(loc(n),v)
 g('glUniform1i',None,I,I)(loc('shadowTex'),0);g('glUniform1i',None,I,I)(loc('wcNearShadowTex'),0)
 for n,v in [('shadowOn',1),('ccIVShadowTexel',1/size),('wcNearShadowTexel',1/size),('wcNearShadowOn',near),('wcFarShadowSpan',span)]:u1(n,v)
 g('glUniform3f',None,I,F,F,F)(loc('sunDirection'),0,0,1)
 mat=(F*16)(2/span,0,0,0,0,2/span,0,0,0,0,1,0,0,0,0,1)
 for n in ('shadowVP','wcNearShadowVP'):g('glUniformMatrix4fv',None,I,I,B,V)(loc(n),1,0,mat)
 g('glViewport',None,I,I,I,I)(0,0,W,H)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value);a=(F*12)(-1,-1,1,-1,1,1,-1,-1,1,1,-1,1);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(a),a,0x88E4)
 p=g('glGetAttribLocation',I,U,S)(pr,b'p');g('glEnableVertexAttribArray',None,U)(p);g('glVertexAttribPointer',None,U,I,U,B,I,V)(p,2,0x1406,0,8,None)
 g('glDrawArrays',None,U,I,I)(4,0,6);assert not g('glGetError',U)()
 px=(B*(W*H*4))();g('glReadPixels',None,I,I,I,I,U,U,V)(0,0,W,H,0x1908,0x1401,px)
 g('glDisableVertexAttribArray',None,U)(p);g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteProgram',None,U)(pr)
 return Image.frombytes('RGBA',(W,H),bytes(px)).getchannel(0)
def stats(im):
 rows=[[im.getpixel((x,y)) for x in range(W)] for y in range(H)]
 return max(abs(a-b) for r in rows for a,b in zip(r,r[1:])),len(set(im.getdata()))
for name,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 fs=re.search(r'(?:let|const) fs=`(.*?)`;',doc.decode(),re.S).group(1)
 actual=fs[fs.index('// Two orthographic cascades'):fs.index('float hash2(vec2 v)')].strip()
 assert actual==new.strip(),name
 for size,span,near in ((1536,120,0),(2048,156,0),(2048,44,1)):
  for depth in (.599,.565):
   for diagonal in (False,True):
    upload(size,depth,diagonal);a,b=probe(old,size,span,near),probe(actual,size,span,near);sa,sb=stats(a),stats(b)
    print(name,size,span,depth,diagonal,'jump/levels',sa,sb,flush=True)
    assert min(b.getdata())==0 and max(b.getdata())==255
    assert sb[1]>sa[1] and sb[0]<sa[0],(sa,sb)
    if name=='main' and near and depth==.565 and diagonal:
     out=Image.new('L',(W,H*2));out.paste(a,(0,0));out.paste(b,(0,H));out.save('/tmp/wc_shadow_ab.png')
print('PASS: both actual emitted shader functions, near and far, diagonal and flat edge; smoother subtexel transition and unchanged full lit/umbra.')

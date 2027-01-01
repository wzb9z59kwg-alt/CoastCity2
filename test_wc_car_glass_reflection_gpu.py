"""Actual authored vehicle source-window GLSL A/B readback (WebGL1/2 source)."""
import ctypes as C,re,json,subprocess,gzip
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
attrs=(I*15)(0x3033,1,0x3040,4|0x40,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3025,16,0x3038)
config=V();count=I();assert bind(E,'eglChooseConfig',I,V,P,C.POINTER(V),I,P)(display,attrs,C.byref(config),1,C.byref(count)) and count.value
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,32,0x3056,32,0x3038))
ctx=bind(E,'eglCreateContext',V,V,V,V,P)(display,config,None,(I*3)(0x3098,3,0x3038))
assert surf and ctx and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
# Real source atlas UVs from a fixed multicolour vehicle.
key='pursuit-saloon';reg=json.loads(Path('wc_author_car_registry.json').read_text())[key]
rgba=np.ascontiguousarray(Image.open('wc_newcar_'+key+'.webp').convert('RGBA'))
dt=np.dtype([('pos','<i2',(3,)),('normal','i1',(3,)),('uv','<u2',(2,)),('tag','<u2')])
raw=gzip.decompress(Path('wc_newcar_'+key+'_uv_near.bin.gz').read_bytes());verts=np.frombuffer(raw,dtype=dt,count=reg['lods']['near']['triangles']*3)
def uvpick(tag,mask):
 a=verts[verts['tag']==tag];ij=np.clip(np.floor(a['uv'].astype(float)*1024/65535).astype(int),0,1023);pix=rgba[ij[:,1],ij[:,0]]
 return (a['uv'].astype(float)/65535)[mask(pix)],pix[mask(pix)]
glass={}
for tag in range(401,405):
 a,p=uvpick(tag,lambda x:x[:,3]>210)
 if len(a):glass[tag]=tuple(a[len(a)//2])
assert len(glass)>=3,glass
uv,pix=uvpick(300,lambda x:x[:,3]==128)
assert len(uv)>10
first=0;second=np.argmax(np.linalg.norm(pix[:,:3].astype(float)-pix[first,:3],axis=1));assert np.linalg.norm(pix[second,:3].astype(float)-pix[first,:3])>30
paints=[tuple(uv[first]),tuple(uv[second])]
print('Actual source atlas sample',key,'pane tags',list(glass),'paint pixels',pix[[first,second]].tolist(),flush=True)
# Actual engine transform, not a bespoke substitute for WebGL2 syntax.
def emitted(doc,modern):
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 a=text.index('function cc44ShaderSource(');b=text.index('function cc44ChooseContext(',a);fn=text[a:b]
 old=fs[:];start=old.index(' if(ivProbeOn>.5&&interiorLight<.5){\n  float ivPaneDist=');end=old.index('\n // Directional collision severity',start);old=old[:start]+old[end:]
 p=subprocess.run(['node','-e',fn+'\nconst d=JSON.parse(require("fs").readFileSync(0,"utf8"));console.log(JSON.stringify([cc44ShaderSource(d[0],false,d[3],true),cc44ShaderSource(d[1],true,d[3],true),cc44ShaderSource(d[2],true,d[3],true)]))'],input=json.dumps([vs,fs,old,modern]),text=True,capture_output=True,check=True)
 return json.loads(p.stdout)
def probe(vs,fs):
 pr=g('glCreateProgram',U)()
 for kind,src in ((0x8B31,vs),(0x8B30,fs)):g('glAttachShader',None,U,U)(pr,shader(kind,src))
 g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
 g('glUseProgram',None,U)(pr)
 loc=lambda n:g('glGetUniformLocation',I,U,S)(pr,n.encode())
 def uni(n,*v):
  l=loc(n)
  if l>=0:g('glUniform'+str(len(v))+'f',None,I,*([F]*len(v)))(l,*v)
 matrix=(F*16)(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
 g('glUniformMatrix4fv',None,I,I,B,V)(loc('vp'),1,0,matrix)
 for name,v in {'pose':(0,0,0,0),'scale':(1,1,1),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'tint':(1,1,1),'eye':(0,0,5),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(0,),'wet':(0,), 'light':(1,), 'sunDirection':(.2,.8,.55), 'wcVehicleTint':(1,), 'wcP4HDR':(0,)}.items():uni(name,*v)
 texs=(U*8)();g('glGenTextures',None,I,C.POINTER(U))(8,texs)
 for i,k in enumerate(['shadowTex','wcNearShadowTex','ivMaterialA','ivMaterialB','ivProbeMap','ccIVCoastMap','wcHumanTex','wcTreeLeafTex']):
  g('glUniform1i',None,I,I)(loc(k),i);g('glActiveTexture',None,U)(0x84C0+i)
  typ=0x8513 if i==4 else 0x0DE1;g('glBindTexture',None,U,U)(typ,texs[i])
  for enum in (0x2801,0x2800):g('glTexParameteri',None,U,U,I)(typ,enum,0x2601)
  for enum in (0x2802,0x2803):g('glTexParameteri',None,U,U,I)(typ,enum,0x812F)
  if i==4:
   # Deterministic known local-probe fixture gives unambiguous colour readback;
   # actual environment capture scheduling is checked separately.
   for face in range(6):
    px=(B*4)(233,113,36,255);g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x8515+face,0,0x1908,1,1,0,0x1908,0x1401,px)
  elif i==6:g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(typ,0,0x1908,1024,1024,0,0x1908,0x1401,rgba.ctypes.data)
  else:
   px=(B*4)(255,255,255,255);g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(typ,0,0x1908,1,1,0,0x1908,0x1401,px)
 g('glViewport',None,I,I,I,I)(0,0,32,32)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 names=[(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]
 for name,dim,off in names:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 vertices=[(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]
 def sample(uv,tag,on=2,center=(0,0,0),eye=(4,0,5),interior=0,impact=0,broken=0,tint=(1,1,1)):
  uni('ivProbeOn',on);uni('ivProbeCenter',*center);uni('eye',*eye);uni('interiorLight',interior);uni('wcCrashGlass',*([impact]*4));uni('cc100Glass',*([broken]*4));uni('tint',*tint)
  vals=[]
  for x,y in vertices:vals.extend([x,y,0,0,0,1,*uv,-1,tag])
  vdata=(F*len(vals))(*vals);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
  g('glClearColor',None,F,F,F,F)(0,0,0,0);g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6);assert g('glGetError',U)()==0
  px=(B*4)();g('glReadPixels',None,I,I,I,I,U,U,V)(16,16,1,1,0x1908,0x1401,px);return tuple(px)
 result={}
 for tag,uv in glass.items():
  for label,args in [('off',dict(on=0)),('near',dict()),('classic',dict(on=1)),('fade',dict(center=(16,0,0))),('outside',dict(center=(40,0,0))),('far-eye',dict(eye=(4,0,60))),('inside',dict(interior=1)),('fracture',dict(impact=.5)),('broken',dict(broken=1)),('shattered',dict(impact=.95))]:
   result[tag,label]=sample(uv,tag/100,**args)
 for j,uv in enumerate(paints):
  for tint in ((1,1,1),(.2,1,.2)):
   result['paint',j,tint]=sample(uv,3.,tint=tint)
 for name,_,_ in names:g('glDisableVertexAttribArray',None,U)(g('glGetAttribLocation',I,U,S)(pr,name))
 g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteTextures',None,I,C.POINTER(U))(8,texs);g('glDeleteProgram',None,U)(pr)
 return result
for mode,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 for modern in (False,True):
  vs,fs,old=emitted(doc,modern);base=probe(vs,old);new=probe(vs,fs)
  for tag in glass:
   for label in ('off','outside','far-eye','inside','broken','shattered'):assert new[tag,label]==base[tag,label],(mode,modern,tag,label,base[tag,label],new[tag,label])
   for label in ('near','classic','fade','fracture'):assert new[tag,label][3]==base[tag,label][3],(mode,modern,tag,label,'opacity changed')
   assert new[tag,'near'][:3]!=base[tag,'near'][:3],(mode,modern,tag,'probe not visible')
   assert new[tag,'classic']==new[tag,'near'],(mode,modern,tag,'Classic/Geo mismatch')
   assert new[tag,'broken']==(0,0,0,0) and new[tag,'shattered']==(0,0,0,0)
   D=lambda a,b:sum(abs(x-y) for x,y in zip(a[:3],b[:3]))
   assert 0<D(new[tag,'fade'],base[tag,'fade'])<D(new[tag,'near'],base[tag,'near'])
  for j in range(2):
   for tint in ((1,1,1),(.2,1,.2)):assert new['paint',j,tint]==base['paint',j,tint]
   assert new['paint',j,(1,1,1)]==new['paint',j,(.2,1,.2)],'fixed multicolour must not receive per-car tint'
  assert new['paint',0,(1,1,1)]!=new['paint',1,(1,1,1)]
  print('PASS',mode,'WebGL'+str(2 if modern else 1),'actual source pane samples',len(glass), 'old/new near',[(tag,base[tag,'near'],new[tag,'near']) for tag in glass], 'fallback/fade/opacity/fracture/source multicolour unchanged',flush=True)
print('Both game modes and both actual engine GLSL routes passed.')


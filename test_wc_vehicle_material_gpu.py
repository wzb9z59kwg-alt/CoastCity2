"""A/B source vehicle paint and tire material pixels. Actual engine WebGL1/2 GLSL via real Mesa, both editions."""
from pathlib import Path
# Reuse production's tested GL binding and shader/pixel helper, not a bespoke shader.
src=Path('test_wc_car_glass_reflection_gpu.py').read_text()
exec(src[:src.index('# Real source atlas UVs')])
def load_car(key):
 global rgba
 reg=json.loads(Path('wc_author_car_registry.json').read_text())[key];rgba=np.ascontiguousarray(Image.open('wc_newcar_'+key+'.webp').convert('RGBA'))
 dt=np.dtype([('pos','<i2',(3,)),('normal','i1',(3,)),('uv','<u2',(2,)),('tag','<u2')]);raw=gzip.decompress(Path('wc_newcar_'+key+'_uv_near.bin.gz').read_bytes());v=np.frombuffer(raw,dtype=dt,count=reg['lods']['near']['triangles']*3)
 out={}
 for name,tags in [('paint',[300]),('tire',[13548,23548]),('glass',[401]),('trim',[0])]:
  a=v[np.isin(v['tag'],tags)];ix=np.clip(np.floor(a['uv'].astype(float)*1024/65535).astype(int),0,1023);px=rgba[ix[:,1],ix[:,0]]
  if name=='glass':a=a[px[:,3]>210]
  elif name=='paint':a=a[px[:,:3].max(axis=1)<240]
  assert len(a)>10,(key,name,len(a));out[name]=tuple(a['uv'][len(a)//2].astype(float)/65535)
 return out

def emitted(doc,modern):
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 a=text.index('function cc44ShaderSource(');b=text.index('function cc44ChooseContext(',a);fn=text[a:b];h=text[text.index('const cc50BaseFS=fs;'):a]
 old=fs[:];a=old.index(' // The pigmented base and glossy transparent finish');b=old.index(' vec3 diffuse=albedo',a)
 old=old[:a]+' float direct=min(2.4,distribution*G*F/max(.08,4.*nv*max(nl,.01)))*nl*light;\n'+old[b:]
 a=old.index('if(M>35.44&&M<35.50){\n // The authored UV');b=old.index('if(M>35.5&&M<39.5){',a);i=old.index('}else{float wheelZ=',a);original=old[i+5:b].rstrip();assert original.endswith('}\n}');original=original[:-1].rstrip()
 old=old[:a]+'if(M>35.44&&M<35.50)'+original+old[b:]
 node=fn+'\nconst d=JSON.parse(require("fs").readFileSync(0,"utf8"));global.location={search:""};global.window={};const inject=Function("fs",d[4]+";return fs;");console.log(JSON.stringify([cc44ShaderSource(d[0],false,d[3],true),cc44ShaderSource(inject(d[1]),true,d[3],true),cc44ShaderSource(inject(d[2]),true,d[3],true)]))'
 p=subprocess.run(['node','-e',node],input=json.dumps([vs,fs,old,modern,h]),text=True,capture_output=True,check=True);return json.loads(p.stdout)

a=src.index('def probe(');b=src.index(' result={}',a);probe=src[a:b];probe=probe.replace('def probe(vs,fs):','def probe(vs,fs,uvs):').replace('tint=(1,1,1)):', 'tint=(1,1,1),normal=(0,0,1),wet=0):').replace("uni('tint',*tint)","uni('tint',*tint);uni('wet',wet)").replace('vals.extend([x,y,0,0,0,1,*uv,-1,tag])','vals.extend([x,y,0,*normal,*uv,-1,tag])')
probe+=''' result={}
 l=np.array([.2,.8,.55]);l/=np.linalg.norm(l);v=np.array([0.,0.,1.]);h=l+v;h/=np.linalg.norm(h);t=np.cross(h,[0,1,0]);t/=np.linalg.norm(t)
 for wet in (0.,1.):
  for deg in (0,2,4,8,12,20,35):
   theta=np.radians(deg);n=h*np.cos(theta)+t*np.sin(theta)
   result['paint',wet,deg]=sample(uvs['paint'],3.,on=0,eye=(.03,.03,5),normal=tuple(n),wet=wet)
 for label,tag in [('paint',3.),('tire',35.48),('trim',0.),('glass',4.01)]:
  for tint in ((1,1,1),(.2,1,.2)):
   for wet in (0.,1.):result[label,tint,wet]=sample(uvs[label],tag,on=2,eye=(4,0,5),wet=wet,tint=tint)
'''
probe+=src[src.index(' for name,_,_ in names:',b):src.index('for mode,doc in',b)];exec(probe)
for mode,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 for modern in (False,True):
  vs,fs,old=emitted(doc,modern)
  for car in ('pursuit-saloon','fastback'):
   uvs=load_car(car);base=probe(vs,old,uvs);new=probe(vs,fs,uvs)
   D=lambda a,b:sum(abs(x-y) for x,y in zip(a[:3],b[:3]))
   for label in ('glass','trim'):
    for tint in ((1,1,1),(.2,1,.2)):
     for wet in (0.,1.):assert base[label,tint,wet]==new[label,tint,wet],(mode,modern,car,label,base[label,tint,wet],new[label,tint,wet])
   for wet in (0.,1.):
    assert new['tire',(1,1,1),wet]==new['tire',(.2,1,.2),wet],'Rubber must not acquire body tint'
    if car=='pursuit-saloon':assert new['paint',(1,1,1),wet]==new['paint',(.2,1,.2),wet],'Original fixed livery must not acquire body tint'
    else:assert new['paint',(1,1,1),wet]!=new['paint',(.2,1,.2),wet],'Palette paint must retain body tint'
   assert any(D(base['tire',(1,1,1),w],new['tire',(1,1,1),w])>0 for w in (0.,1.))
   assert any(D(base['paint',w,d],new['paint',w,d])>0 for w in (0.,1.) for d in (0,2,4,8,12)),(mode,modern,car,'coat no pixel response')
   assert all(new['paint',w,d][3]==base['paint',w,d][3]==255 for w in (0.,1.) for d in (0,2,4,8,12,20,35))
   print('PASS',mode,'WebGL'+str(2 if modern else 1),car,'actual old/new dry head-on coat',[(d,base['paint',0.,d],new['paint',0.,d]) for d in (0,2,4,8,12,20,35)],'wet tire',base['tire',(1,1,1),1.],new['tire',(1,1,1),1.],flush=True)
print('PASS actual authored source geometry UV, fixed vs tintable body, tire, trim, pane opacity, both modes and actual dynamic shader routes.')

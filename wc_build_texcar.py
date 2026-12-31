"""Actual Mint CC0 GLB positions/normals/UVs and texture-defined materials.
Manual UV chart windows follow the published source texture boundaries, not approximate per-face colors.
All eight vehicles retain source exterior topology, four game wheel pivots, and real Mint source seats/dash.
Near asset = 15 byte/source exterior vertex + appended 14 byte/source cabin vertex."""
from investigate import *
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
from scipy.ndimage import maximum_filter, gaussian_filter, binary_closing, binary_fill_holes
from PIL import Image,ImageDraw
import hashlib

SPECS={
 'sedan':('realistic-modern-car',1.32,[2.833,2.109,2.266],[0,.683,-.02],.765),
 'suv':('white-suv',1.84,[2.616,2.393,2.312],[0,.882,-.021],.880),
 'black':('black-car',1.32,[2.839,2.204,2.299],[.001,.672,-.02],.079),
 'classic':('two-door-sedan',1.32,[2.856,2.045,2.265],[-.001,.685,-.0177],.44),
 'luxury':('bronze-luxury-sedan',1.49,[3.127,2.811,2.285],[-.001,.738,-.033],.186),
 'sport':('yellow-sports-car',1.19,[2.574,2.338,2.299],[-.001,.602,.026],.668),
 'hyper':('track-only-hypercar',1.20,[2.697,2.571,2.312],[.002,.602,.030],.371),
 'van':('minivan',1.84,[2.934,2.633,2.285],[0,.912,-.02],.866),
}
N=2048
# UV chart coordinates measured against the actual 768px inspection images.
# These outlines delimit genuine source pane islands; baked reflections inside a pane do not create opaque islands.
PANE_CHARTS={
 'sedan':[
  [(110,148),(125,142),(151,141),(178,144),(210,147),(239,157),(241,190),(244,294),(220,300),(180,311),(151,313),(137,306),(132,267),(132,225),(119,193)],
  [(412,152),(438,149),(468,148),(493,149),(500,158),(505,197),(508,243),(504,276),(497,285),(412,282),(409,260)],
  [(147,518),(158,514),(202,511),(254,511),(254,551),(218,556),(188,551),(157,543),(145,532)],
  [(258,512),(310,511),(360,507),(395,508),(377,525),(352,540),(320,550),(262,554)],
  [(585,348),(599,352),(607,365),(604,420),(603,459),(600,468),(556,467),(557,422),(564,382),(574,354)],
  [(556,472),(600,473),(596,519),(595,578),(590,596),(578,582),(565,555),(557,521)]],
 'suv':[
  [(34,78),(47,75),(150,75),(158,83),(159,109),(151,116),(41,116),(34,108)],
  [(466,89),(486,82),(526,79),(541,85),(547,120),(545,197),(540,234),(513,230),(458,217),(463,185)],
  [(164,425),(188,416),(238,417),(280,421),(280,511),(224,511),(191,502),(164,478)],
  [(286,422),(329,423),(329,512),(287,511)],
  [(335,424),(389,428),(445,432),(480,432),(463,452),(433,472),(388,492),(336,508)],
  [(206,161),(221,151),(233,158),(243,177),(241,211),(227,217),(201,210),(200,179)],
  [(505,534),(520,539),(535,555),(540,609),(539,666),(533,679),(516,673),(505,653)],
 ],
 'black':[
  [(7,277),(18,268),(49,268),(108,269),(143,278),(148,299),(147,360),(141,398),(125,405),(57,402),(10,397)],
  [(281,277),(304,265),(328,269),(342,282),(355,317),(359,370),(353,407),(337,441),(320,444),(278,428),(270,399),(277,348)],
  [(6,158),(62,156),(134,156),(180,159),(179,212),(123,214),(71,210),(38,199),(14,183)],
  [(185,160),(235,158),(281,159),(320,166),(303,187),(273,203),(226,211),(186,214)],
  [(262,218),(313,213),(364,214),(411,217),(412,265),(357,265),(309,260),(275,250)],
  [(418,218),(462,214),(504,214),(553,213),(582,218),(556,239),(522,254),(477,264),(419,268)],
 ],
 'classic':[
  [(313,185),(335,174),(369,168),(381,173),(383,214),(381,283),(377,340),(311,339),(313,270)],
  [(414,163),(463,161),(532,161),(555,169),(570,208),(570,222),(552,228),(424,228),(410,226),(412,206)],
  [(601,158),(627,144),(643,148),(640,216),(594,219),(594,188)],
  [(427,28),(456,27),(464,39),(463,112),(429,112)],
  [(672,2),(748,2),(747,47),(672,47)],
  [(673,55),(713,55),(714,106),(708,122),(673,115)]],
 'luxury':[
  [(111,161),(126,152),(163,150),(199,151),(200,191),(150,190),(125,179)],
  [(207,151),(253,151),(296,150),(325,153),(319,188),(254,194),(212,190)],
  [(603,290),(629,280),(632,318),(632,397),(584,397),(584,352),(590,321)],
  [(584,404),(632,405),(632,490),(629,527),(620,539),(600,522),(589,498),(584,456)],
  [(153,414),(180,409),(215,417),(237,429),(237,531),(218,537),(174,532),(149,522),(145,474)],
  [(448,425),(477,421),(520,421),(541,427),(539,532),(448,535)]
 ],
 'sport':[
  [(94,132),(111,126),(170,124),(224,128),(264,136),(250,150),(220,164),(169,165),(126,155)],
  [(348,129),(369,122),(423,120),(442,144),(434,159),(376,184),(352,164)],
  [(283,229),(323,224),(353,227),(375,235),(381,270),(379,322),(367,344),(309,345),(280,334)],
  [(199,480),(216,458),(246,431),(287,407),(313,396),(344,392),(323,416),(285,443),(244,464)],
  [(520,657),(547,655),(604,656),(621,663),(624,735),(617,748),(542,750),(519,743)]
 ],
 'van':[
  [(385,112),(409,111),(484,111),(516,110),(526,118),(525,153),(514,158),(388,155),(379,148),(380,122)],
  [(88,282),(102,277),(174,278),(180,291),(179,320),(147,323),(107,320),(94,310)],
  [(193,279),(275,279),(282,288),(278,322),(195,322)],
  [(301,279),(373,277),(375,300),(353,319),(299,322)],
  [(387,276),(444,276),(430,289),(412,308),(385,317)],
  [(39,453),(75,448),(116,448),(165,451),(175,466),(176,565),(160,579),(93,590),(52,594),(40,574)],
  [(111,690),(162,689),(178,698),(179,725),(155,724),(126,709)],
  [(193,690),(254,690),(260,703),(258,742),(221,739),(192,729)],
  [(279,693),(350,696),(350,744),(277,743)],
  [(367,699),(451,702),(465,714),(451,738),(420,748),(369,745)],
 ],
}
def smooth(a,b,x):
 q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)

def wheels(p,f,name):
 u,inv=np.unique(np.round(p,5),axis=0,return_inverse=True)
 f2=inv[f];a=np.concatenate([f2[:,0],f2[:,1],f2[:,2]]);b=np.concatenate([f2[:,1],f2[:,2],f2[:,0]])
 _,l=connected_components(coo_matrix((np.ones(len(a)),(a,b)),shape=(len(u),len(u))),directed=False)
 label=l[inv];tc=label[f[:,0]];count=np.bincount(tc);groups=np.zeros(len(f),np.int8)
 for j in np.argsort(count)[::-1][1:]:
  q=p[label==j];mid=(q.min(0)+q.max(0))/2;ext=q.max(0)-q.min(0)
  if abs(mid[0])>.2 and abs(mid[2])>.25 and mid[1]<-.05 and ext[1]<.43 and ext[2]<.43:
   groups[tc==j]=(2 if mid[2]>0 else 0)+(2 if mid[0]>0 else 1)
 fused={
 'black-car':[(True,.597,-.149,.156,.256,.388)],
 'two-door-sedan':[(False,-.500,-.168,.153,.260,.352)],
 'bronze-luxury-sedan':[(False,-.526,-.134,.142,.220,.340),(True,.626,-.135,.142,.220,.340)],
 'yellow-sports-car':[(False,-.595,-.111,.153,.255,.426),(True,.522,-.112,.153,.255,.426)],
 'track-only-hypercar':[(False,-.590,-.101,.145,.226,.427),(True,.498,-.103,.144,.226,.427)],
 }
 for front,cz,cy,r,xlo,xhi in fused.get(name,[]):
  for sign in [-1,1]:
   v=p[f];x=v[:,:,0]*sign;rad=np.hypot(v[:,:,1]-cy,v[:,:,2]-cz)
   hit=(groups==0)&np.all((x>=xlo)&(x<=xhi)&(rad<=r)&(v[:,:,1]<=cy+r),axis=1)
   groups[hit]=(2 if front else 0)+(1 if sign<0 else 2)
 assert set(groups)=={0,1,2,3,4}
 return groups
def raster(uv,faces,select,sz=N):
 im=Image.new('L',(sz,sz),0);d=ImageDraw.Draw(im);q=uv[faces]*np.array([sz-1,sz-1])
 for tri in q[select]:d.polygon([tuple(pt) for pt in tri],fill=255)
 return np.asarray(im,dtype=np.float32)/255
def chart_mask(key):
 im=Image.new('L',(N,N),0);d=ImageDraw.Draw(im)
 for poly in PANE_CHARTS.get(key,[]):d.polygon([(x*N/768,y*N/768) for x,y in poly],fill=255)
 return gaussian_filter(np.asarray(im,dtype=np.float32)/255,1.2)

def hyper_pane_mask(p,n,uv,f,body):
 # Bake continuously shaped canopy panes onto actual source UVs and true curved shell.
 # Geometry-derived local coordinates avoid using the irregular old per-triangle material assignment.
 lo=p.min(0);hi=p.max(0);sc=np.array([1.088/max(abs(lo[0]),abs(hi[0])),1.20/(hi[1]-lo[1]),4.3/(hi[2]-lo[2])])
 q=p*sc+np.array([0,-lo[1]*sc[1],-(hi[2]+lo[2])*.5*sc[2]])
 nn=n/sc;nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-8)
 atlas=np.zeros((N,N),np.float32)
 sel=body&(q[f,1].max(1)>.64)&(q[f,2].min(1)<1.02)&(q[f,2].max(1)>-1.10)&(abs(q[f,0]).min(1)<.80)
 for trip in f[sel]:
  t=uv[trip]*(N-1);mn=np.maximum(np.floor(t.min(0)).astype(int),0);mx=np.minimum(np.ceil(t.max(0)).astype(int),N-1)
  if (mx<mn).any():continue
  A,B,C=t;v0=B-A;v1=C-A;den=v0[0]*v1[1]-v0[1]*v1[0]
  if abs(den)<1e-8:continue
  X,Y=np.meshgrid(np.arange(mn[0],mx[0]+1),np.arange(mn[1],mx[1]+1));dx=X-A[0];dy=Y-A[1]
  b=(dx*v1[1]-dy*v1[0])/den;c=(v0[0]*dy-v0[1]*dx)/den;a=1-b-c
  inface=(a>=-.04)&(b>=-.04)&(c>=-.04)
  if not inface.any():continue
  weights=np.stack((a,b,c),axis=-1);pos=weights@q[trip];nor=weights@nn[trip]
  x,y,z=pos.transpose(2,0,1);nx,ny,nz=nor.transpose(2,0,1)
  # Windshield trapezoid on upward/forward-sloping canopy, rear pane at opposite end.
  front=np.minimum.reduce([y-.67,1.075-y,z-.10,.91-z,.49-abs(x),nz-.09])
  rear=np.minimum.reduce([y-.72,1.085-y,-.34-z,z+.99,.50-abs(x),-nz-.08])
  # Side glass gently tapers toward pillars. Roof center is deliberately opaque.
  top=1.035-.125*np.clip(abs(z+.15)/.72,0,1)
  bot=.73+.06*np.clip((z-.05)/.45,0,1)
  side=np.minimum.reduce([y-bot,top-y,z+.70,.37-.12*np.clip((y-.76)/.29,0,1)-z,abs(x)-.36,.79-abs(x),abs(nx)-.25,.88-ny])
  v=smooth(-.012,.012,np.maximum.reduce([front,rear,side]))*inface
  patch=atlas[mn[1]:mx[1]+1,mn[0]:mx[0]+1];np.maximum(patch,v,out=patch)
 return gaussian_filter(maximum_filter(atlas,size=3),1.0)

# Source cabin meshes: vertex cluster prior to instancing, preserve actual triangles, normals, diffuse samples.
def source_cabin_lod(name,desired,clip=None):
 p,n,uv,f=load(name)
 if clip is not None:f=f[np.all(clip(p[f]),axis=1)]
 keep=np.unique(f);p0=p[keep];n0=n[keep];uv0=uv[keep];f=np.searchsorted(keep,f)
 lo=p0.min(0);hi=p0.max(0);span=hi-lo;q=(p0-lo)/span
 tex=np.asarray(Image.open(name+'_0.png').convert('RGB'));xy=np.clip(np.round(uv0*[tex.shape[1]-1,tex.shape[0]-1]).astype(int),0,tex.shape[0]-1);c=tex[xy[:,1],xy[:,0]]/255
 best=None
 for vox in [.030,.04,.05,.06,.07,.08,.095,.11,.13,.15,.18,.21,.24,.28,.32]:
  # Position and coarse normal partitions retain upholstery curves / seams.
  k=np.column_stack((np.floor(q/vox).astype(int),np.floor((n0+1)*.90).astype(int)))
  _,inv=np.unique(k,axis=0,return_inverse=True);size=int(inv.max()+1);weight=np.bincount(inv)
  qp=np.stack([np.bincount(inv,weights=p0[:,i])/weight for i in range(3)],axis=1)
  qn=np.stack([np.bincount(inv,weights=n0[:,i])/weight for i in range(3)],axis=1);qn/=np.maximum(np.linalg.norm(qn,axis=1,keepdims=True),1e-8)
  qc=np.stack([np.bincount(inv,weights=c[:,i])/weight for i in range(3)],axis=1)
  ff=inv[f];ff=ff[(ff[:,0]!=ff[:,1])&(ff[:,1]!=ff[:,2])&(ff[:,2]!=ff[:,0])]
  _,unique=np.unique(np.sort(ff,axis=1),axis=0,return_index=True);ff=ff[np.sort(unique)]
  best=(qp,qn,qc,ff)
  if len(ff)<desired:break
 print('source interior',name,'faces',len(best[3]),flush=True)
 return best

SEAT=source_cabin_lod('car-front-seat',720)
DASH=source_cabin_lod('car-interior-dashboard',980,lambda p:p[:,:,2]<.30)
CAB_DT=np.dtype([('pos','<i2',(3,)),('normal','i1',(3,)),('color','u1',(3,)),('mat','<u2')])
def cabin_pack(key):
 # Actual source seat and dashboard assets; scale to safe car roof/cabin physical envelope.
 specs={
  'sedan':(.30,.70,.60,.40,.48,.59,0.,-.66,.78),
  'black':(.30,.66,.54,.38,.45,.56,0.,-.66,.75),
  'classic':(.28,.65,.53,.39,.45,.57,0.,-.68,.74),
  'luxury':(.32,.78,.62,.40,.47,.59,0.,-.65,.80),
  'suv':(.40,.88,.79,.43,.48,.60,.03,-.74,1.06),
  'van':(.40,.85,.77,.42,.48,.60,.04,-.73,1.06),
  'sport':(.25,.65,0.,.32,.42,.53,-.15,0.,.64),
  'hyper':(.25,.59,0.,.30,.40,.49,-.13,0.,.60),
 }
 floor,hfront,hrear,x,width,depth,zfront,zrear,dash_y=specs[key]
 chunks=[]
 def add(mesh,dim,at,rotate=False):
  p,n,c,f=mesh;lo=p.min(0);hi=p.max(0);sc=np.array(dim)/(hi-lo)
  q=(p-(lo+hi)/2)*sc;q[:,1]+=dim[1]/2
  nn=n/sc
  if rotate:q[:,[0,2]]*=-1;nn[:,[0,2]]*=-1
  q+=np.array(at);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-8)
  b=np.zeros(len(f)*3,dtype=CAB_DT);b['pos']=np.round(q[f].reshape(-1,3)*1000);b['normal']=np.clip(np.round(nn[f].reshape(-1,3)*127),-127,127);b['color']=np.clip(np.round(c[f].reshape(-1,3)*255),0,255);chunks.append(b)
 for sx in [-x,x]:
  add(SEAT,(width,hfront,depth),(sx,floor,zfront))
  if hrear:add(SEAT,(width,hrear,depth*.84),(sx,floor,zrear))
 add(DASH,(1.27 if key in ['sport','hyper'] else 1.43,.34 if key in ['sport','hyper'] else .40,.73),(0,dash_y-(.34 if key in ['sport','hyper'] else .40),.61),True)
 return np.concatenate(chunks)

def export(key,spec):
 name,H,ms,mo,paint_ref=spec;p,n,uv,f=load(name);group=wheels(p,f,name)
 op,on,oc,om=old(key);ot=op.reshape(-1,3,3).mean(1);mt=om[::3];oldnorm=on.reshape(-1,3,3).mean(1);srcn=n[f].mean(1)
 match=p[f].mean(1)*np.array(ms)+np.array(mo);oi=np.where(mt<99)[0];dist,ix=cKDTree(ot[oi]).query(match,k=8);ix=oi[ix]
 norm=srcn/np.maximum(np.linalg.norm(srcn,axis=1,keepdims=True),1e-8);onorm=oldnorm[ix]/np.maximum(np.linalg.norm(oldnorm[ix],axis=2,keepdims=True),1e-8)
 sim=np.sum(norm[:,None,:]*onorm,axis=2);weight=np.exp(-dist/.028)*np.maximum(.05,(sim+1)/2)**2
 chosen=mt[ix];wsum=weight.sum(1)
 probs=[(weight*(abs(chosen-(4.01+.01*k))<.003)).sum(1)/np.maximum(wsum,1e-8) for k in range(4)]
 prob=np.stack(probs,axis=1);glassp=prob.max(1);pane=prob.argmax(1)
 paintp=(weight*(abs(chosen-3)<.03)).sum(1)/np.maximum(wsum,1e-8)
 body=group==0
 pseed=body&(paintp>.12)&(match[:,1]>.22)
 allbody=np.clip(gaussian_filter(maximum_filter(raster(uv,f,body),size=11),.7),0,1)
 pm=gaussian_filter(maximum_filter(raster(uv,f,pseed),size=9),1.25)
 wb=maximum_filter(raster(uv,f,~body),size=5)
 # Source pane alpha exactly follows full source UV chart outlines, not prior per-face materials.
 # Hypercar has fragmented UVs: derive pane candidates from windshield-facing normals and old pane locality,
 # exclude horizontal roof panels (source opaque canopy), fill tiny raster holes and smooth boundaries.
 if key in PANE_CHARTS:glass=chart_mask(key)
 else:
  glass=hyper_pane_mask(p,n,uv,f,body)
 al=np.asarray(Image.open(name+'_0.png').convert('RGB'),dtype=np.float32)/255
 mr=np.asarray(Image.open(name+'_1.png').convert('RGB'),dtype=np.float32)/255
 lum=al@np.array([.2126,.7152,.0722]);sat=al.max(2)-al.min(2);rough=mr[:,:,1]
 # Source diffuse hue/roughness define paint; broaden on actual body charts, never old triangular hard labels.
 if key=='black':
  paint=np.maximum(pm,.95*allbody)*(1-smooth(.46,.69,rough))*(1-smooth(.14,.28,sat))
 elif key=='classic':
  paint=allbody*smooth(.015,.065,al[:,:,2]-al[:,:,0])*smooth(.10,.22,lum)
 elif key=='luxury':
  paint=allbody*smooth(.004,.033,al[:,:,0]-al[:,:,2])
 elif key=='sport':
  paint=allbody*smooth(.10,.30,al[:,:,0]-al[:,:,2])*smooth(.23,.44,lum)
 elif key=='hyper':
  paint=np.maximum(pm,.90*allbody)*smooth(.12,.25,lum)*(1-smooth(.85,.98,rough))
 else:
  paint=allbody*smooth(.28,.50,lum)*(1-smooth(.14,.30,sat))
  if key=='van':paint=np.maximum(paint,pm*smooth(.15,.30,lum)*(1-smooth(.12,.26,sat)))
 # A UV chart outline never opens holes in underbody, roof underside or wheel geometry.
 geom_pane=body&(match[:,1]>H*.43)&(norm[:,1]>-.45)
 valid_geom=maximum_filter(raster(uv,f,geom_pane),size=9)
 glass=np.clip(glass*(1-wb)*valid_geom,0,1)
 # Verified published diffuse lamp islands at 1024px; restore original RGB/tint-neutral mask.
 # Preserve genuine lens/LED region only, never neighbouring body paint.
 lamp_charts={
  'sedan':[
   [(162,329),(155,337),(151,352),(150,397),(153,416),(175,417),(175,397),(174,376),(173,350),(169,332)],
   [(113,332),(118,343),(118,376),(112,392),(105,385),(105,353)],
   [(608,483),(615,494),(622,510),(623,539),(621,554),(614,568),(600,583),(599,570),(601,540),(604,511)],
   [(657,495),(665,502),(674,516),(680,542),(680,554),(672,560),(661,550),(656,536),(655,514)],
  ],
  'black':[
   [(174,133),(185,135),(210,142),(234,147),(234,157),(203,153),(179,150),(174,146)],
   [(374,145),(396,139),(421,135),(438,132),(441,142),(435,153),(410,153),(374,156)],
   [(239,565),(266,565),(292,566),(294,574),(268,573),(239,572)],
   [(622,712),(639,705),(650,700),(661,710),(659,719),(644,717),(625,716)],
  ],
  'suv':[
   [(735,102),(749,106),(756,113),(758,166),(745,167),(737,158)],
   [(792,117),(804,118),(805,162),(799,170),(792,166)],
   [(736,308),(746,307),(756,313),(756,354),(745,353),(737,347)],
   [(792,309),(804,307),(805,350),(798,358),(792,349)],
   [(702,407),(711,410),(719,419),(717,428),(706,438),(702,431),(710,420)],
  ],
  'van':[
   [(673,891),(690,893),(709,899),(717,908),(703,918),(687,915),(674,907)],
   [(863,903),(876,893),(899,886),(912,891),(913,905),(900,916),(882,918)],
  ],
  'hyper':[
   [(667,46),(673,47),(675,59),(679,74),(674,79),(668,70),(664,57)],
  ],
 }
 if key in lamp_charts:
  lamps=Image.new('L',(N,N),0);ld=ImageDraw.Draw(lamps)
  for polygon in lamp_charts[key]:ld.polygon([(x*N/1024,y*N/1024) for x,y in polygon],fill=255)
  source_lamps=gaussian_filter(maximum_filter(np.asarray(lamps,dtype=np.float32)/255,size=3),.8)
  paint*=1-source_lamps
 paint=np.clip(gaussian_filter(paint,.6)*(1-wb)*(1-glass),0,1)
 neutral=np.clip(lum/paint_ref*.88,.52 if key=='van' else .28,1.)
 recolor=al*(1-paint[:,:,None])+neutral[:,:,None]*paint[:,:,None]
 alpha=np.where(glass>.015,.5+.5*glass,.5-.375*paint)
 atlas=np.uint8(np.round(np.clip(np.dstack((recolor,alpha)),0,1)*255))
 # Resize channels independently: alpha is a data mask, NOT image opacity.
 im=Image.merge('RGBA',[Image.fromarray(atlas[:,:,i]).resize((1024,1024),Image.Resampling.LANCZOS) for i in range(4)])
 im.save('wc_texcar_'+key+'.webp',quality=93,method=4,exact=True)
 test=np.asarray(Image.open('wc_texcar_'+key+'.webp').convert('RGBA'));assert np.max(abs(test[:,:,3].astype(int)-np.asarray(im)[:,:,3].astype(int)))==0
 # Ensure every UV triangle which overlaps a real pane chart has a duplicated GPU glass/frame pass.
 # Dense barycentric sampling + nearest source surface/direction fallback, avoiding geometry subdivision.
 uvtri=uv[f];samples=np.array([[a/6,b/6,1-(a+b)/6] for a in range(7) for b in range(7-a)])
 st=np.einsum('sb,fbi->fsi',samples,uvtri);xy=np.clip(np.round(st*(N-1)).astype(int),0,N-1)
 glasst=glass[xy[:,:,1],xy[:,:,0]];painted=paint[xy[:,:,1],xy[:,:,0]]
 pane_candidate=body&(np.max(glasst,1)>.05)
 # Strong old pane labels denote existing front/rear/left/right damage group; normal fallback for uncertain edges.
 direction=np.where(abs(norm[:,2])>abs(norm[:,0]),np.where(norm[:,2]>0,0,1),np.where(norm[:,0]<0,2,3))
 pane=np.where(glassp>.08,pane,direction)
 tags=np.where(pane_candidate,401+pane,np.where(body&(painted.mean(1)>.12),300,0)).astype(np.uint16)
 tags[group>0]=np.where(group[group>0]>=3,10000,20000)
 lo=p.min(0);hi=p.max(0);scale=np.array([1.088/max(abs(lo[0]),abs(hi[0])),H/(hi[1]-lo[1]),4.3/(hi[2]-lo[2])])
 q=p*scale+np.array([0,-lo[1]*scale[1],-(hi[2]+lo[2])*.5*scale[2]])
 pos=q[f].copy();normal=(n/scale)[f].copy()
 for j in [1,2,3,4]:
  ix=group==j;w=p[f[ix]];mn=w.min((0,1));mx=w.max((0,1));middle=(mn+mx)/2
  sign=-1 if j in [1,3] else 1;front=j>=3
  fac=np.array([.300/(mx[0]-mn[0]),.710/(mx[1]-mn[1]),.710/(mx[2]-mn[2])])
  pos[ix]=(w-middle)*fac+[sign*.920,.355,1.34 if front else -1.34]
  normal[ix]=n[f[ix]]/fac
 normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-8)
 # Keep source tyre/rim distinction and existing rubber/deformation shader tags.
 pc=pos.mean(1);rad=np.hypot(pc[:,1]-.355,pc[:,2]-np.where(group>=3,1.34,-1.34))
 lumt=lum[xy[:,:,1],xy[:,:,0]].mean(1);rt=rough[xy[:,:,1],xy[:,:,0]].mean(1)
 tyre=(group>0)&(rad>.22)&((rt>.58)|(lumt<.14))
 tags[tyre]+=3548
 dt=np.dtype([('pos','<i2',(3,)),('normal','i1',(3,)),('uv','<u2',(2,)),('mat','<u2')]);data=np.empty(len(f)*3,dtype=dt)
 data['pos']=np.round(pos.reshape(-1,3)*1000).astype(np.int16);data['normal']=np.clip(np.round(normal.reshape(-1,3)*127),-127,127).astype(np.int8)
 data['uv']=np.clip(np.round(uvtri.reshape(-1,2)*65535),0,65535).astype(np.uint16);data['mat']=np.repeat(tags,3)
 assert data.dtype.itemsize==15 and np.max(np.abs(data['pos'][:,0]))<=1150 and data['pos'][:,1].min()>=-10 and data['pos'][:,1].max()<=1860 and np.max(np.abs(data['pos'][:,2]))<=2180
 cab=cabin_pack(key);assert cab['pos'][:,1].max()<H*1000-100 and np.max(np.abs(cab['pos'][:,0]))<=.82*1000
 with gzip.open('wc_texcar_'+key+'_near.bin.gz','wb',compresslevel=9) as o:o.write(data.tobytes());o.write(cab.tobytes())
 m=al.copy();m=m*(1-.65*paint[:,:,None])+np.array([.93,.36,.15])*paint[:,:,None]*.65;m=m*(1-.75*glass[:,:,None])+np.array([.05,.80,.95])*glass[:,:,None]*.75
 Image.fromarray(np.uint8(m*255)).resize((768,768),Image.Resampling.LANCZOS).save(key+'_atlas_mask.jpg',quality=92)
 result={'key':key,'source':name+'.glb','sha256':hashlib.sha256(Path(name+'.glb').read_bytes()).hexdigest(),'triangles':len(f),'cabin_triangles':len(cab)//3,'glass_candidate':{str(k):int(np.sum(tags==k)) for k in [401,402,403,404]},'wheel_triangles':{str(k):int((group==k).sum()) for k in range(1,5)},'tyre_triangles':int(tyre.sum()),'paint_pixel_fraction':float((paint>.5).mean()),'glass_pixel_fraction':float((glass>.5).mean()),'bounds_mm':[data['pos'].min(0).tolist(),data['pos'].max(0).tolist()],'cabin_bounds_mm':[cab['pos'].min(0).tolist(),cab['pos'].max(0).tolist()],'gzip_bytes':Path('wc_texcar_'+key+'_near.bin.gz').stat().st_size,'texture_bytes':Path('wc_texcar_'+key+'.webp').stat().st_size}
 print(result,flush=True);return result
if __name__=='__main__':
 report=[export(k,v) for k,v in SPECS.items()]
 Path('wc_texcar_manifest.json').write_text(json.dumps({'vehicles':report,'interiors':[{ 'source':name+'.glb','sha256':hashlib.sha256(Path(name+'.glb').read_bytes()).hexdigest(),'triangles':len(mesh[3])}for name,mesh in [('car-front-seat',SEAT),('car-interior-dashboard',DASH)]]},indent=2))

"""Generate fictional Wurst City police uniform variants from existing Human V3 mesh assets.

Requires Pillow/numpy; uses only original Human V3 geometry, texture inputs, and
an original procedural navy uniform design. No new gameplay or combat logic.
"""
import argparse, gzip, hashlib, io, json, struct
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def load(path):
    raw=gzip.decompress(path.read_bytes()); magic,n=struct.unpack_from('<4sI',raw)
    assert magic==b'WHV3' and n%4==0
    return json.loads(raw[8:8+n]),raw[8+n:]

def vertices(raw,p):
    xyz=np.ndarray((p['vertices'],3),dtype='<f4',buffer=raw,offset=p['offset'],strides=(32,4))
    normal=np.ndarray((p['vertices'],3),dtype='<i2',buffer=raw,offset=p['offset']+12,strides=(32,2)).astype(float)/32767
    uv=np.ndarray((p['vertices'],2),dtype='<u2',buffer=raw,offset=p['offset']+18,strides=(32,2)).astype(float)/65535
    tri=np.frombuffer(raw,dtype='<u2',count=p['indices'],offset=p['indexOffset']).reshape(-1,3)
    return xyz,normal,uv,tri

def save_texture(img,out):
    stream=io.BytesIO();img.save(stream,format='JPEG',quality=90,optimize=True,subsampling=0)
    data=stream.getvalue();name=hashlib.sha256(data).hexdigest()[:16]+'.jpg';(out/name).write_bytes(data);return name

def textmask(text,width=384,height=96):
    im=Image.new('L',(width,height));d=ImageDraw.Draw(im)
    try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',64)
    except OSError:font=ImageFont.load_default(size=48)
    b=d.textbbox((0,0),text,font=font);d.text(((width-(b[2]-b[0]))/2-b[0],(height-(b[3]-b[1]))/2-b[1]),text,font=font,fill=255)
    return np.asarray(im)

def badge_mask():
    im=Image.new('L',(128,128));d=ImageDraw.Draw(im)
    d.polygon([(18,12),(110,12),(108,73),(96,92),(64,119),(32,92),(20,73)],fill=245)
    d.polygon([(27,21),(101,21),(98,72),(88,88),(64,108),(40,88),(30,72)],fill=100)
    try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',60)
    except OSError:font=ImageFont.load_default(size=48)
    d.text((64,56),'W',font=font,anchor='mm',fill=245);return np.asarray(im)

def stamp(mask,x,y,centerx,centery,width,height):
    u=(x-centerx)/width+.5;v=.5-(y-centery)/height
    inside=(u>=0)&(u<1)&(v>=0)&(v<1)
    result=np.zeros(x.shape,dtype=np.float32)
    result[inside]=mask[(v[inside]*(mask.shape[0]-1)).astype(int),(u[inside]*(mask.shape[1]-1)).astype(int)]/255
    return result

def uniform_texture(source,payload,part,out):
    src=Image.open(source).convert('RGB');src.thumbnail((1024,1024),Image.Resampling.LANCZOS)
    w,h=src.size;rgb=np.asarray(src,dtype=np.float32);gray=rgb.mean(axis=2)
    # Dampen original casual logos and stripes while retaining subtle fabric folds.
    detail=np.asarray(src.convert('L').filter(ImageFilter.GaussianBlur(radius=1.2)),dtype=np.float32)
    detail=np.clip((gray-detail)*.07+(detail-128)*.10,-13,13)
    # UV-bake a simple, new uniform layout directly onto the skinned garment.
    xyz,norm,uv,tri=vertices(payload,part);uv=uv*np.array([w-1,h-1])
    world=np.zeros((h,w,3),dtype=np.float32);normal=np.zeros_like(world);covered=np.zeros((h,w),dtype=bool)
    for ids in tri:
        a,b,c=uv[ids];x0=max(0,int(np.floor(min(a[0],b[0],c[0]))));x1=min(w-1,int(np.ceil(max(a[0],b[0],c[0]))));y0=max(0,int(np.floor(min(a[1],b[1],c[1]))));y1=min(h-1,int(np.ceil(max(a[1],b[1],c[1]))))
        if x1<x0 or y1<y0:continue
        d0=b-a;d1=c-a;det=d0[0]*d1[1]-d0[1]*d1[0]
        if abs(det)<1e-8:continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));dx=X-a[0];dy=Y-a[1]
        q=(dx*d1[1]-dy*d1[0])/det;r=(d0[0]*dy-d0[1]*dx)/det
        valid=(q>=-.003)&(r>=-.003)&(q+r<=1.003)
        if not valid.any():continue
        ww=np.stack((1-q-r,q,r),axis=-1);sl=np.s_[y0:y1+1,x0:x1+1]
        world[sl][valid]=(ww@xyz[ids])[valid];normal[sl][valid]=(ww@norm[ids])[valid];covered[sl][valid]=True
    x,y,z=world.transpose(2,0,1);nz=normal[:,:,2]
    base=np.zeros((h,w,3),dtype=np.float32)+np.array([28,40,59])
    shirt=(y>1.015)&covered;base[shirt]=[38,66,100]
    base+=detail[:,:,None];base[~covered]=[32,45,65]
    # Fictional shoulder flashes, dark belt, and cloth chest panel.
    band=covered&(y>.985)&(y<1.035);base[band]=[23,29,39]
    bandstripe=covered&(np.abs(x)>.205)&(y>1.37)&(y<1.445)
    base[bandstripe]=[70,114,150]
    chest=covered&(nz>.25)&(z>.025)&(np.abs(x)<.145)&(y>1.19)&(y<1.40)
    base[chest]*=.92
    front=covered&(nz>.22)&(z>.025)&(y>1.16)
    back=covered&(nz<-.22)&(z<-.015)&(y>1.16)
    # Front and back text remain horizontally aligned on the 3D garment even if
    # source atlas islands are rotated; back letters are reversed in x.
    text=textmask('POLIZEI')
    mask=stamp(text,x,y,.081,1.345,.122,.043)*front
    mask2=stamp(text,-x,y,0,1.347,.265,.068)*back
    mask3=stamp(badge_mask(),x,y,-.083,1.345,.058,.071)*front
    for m,col in [(mask,[202,216,231]),(mask2,[218,228,237]),(mask3,[193,213,225])]:
        a=m[:,:,None];base=base*(1-a)+np.array(col)*a
    # Fill atlas seam pixels from nearest covered pixel, preventing dark edge bleed.
    # A two-pixel dilation is enough for the native linear sampler.
    for _ in range(2):
        add=np.zeros_like(covered);acc=np.zeros_like(base);count=np.zeros((h,w),np.float32)
        for ax,shift in [(0,1),(0,-1),(1,1),(1,-1)]:
            k=np.roll(covered,shift,axis=ax)&~covered
            if ax==0:k[0 if shift==1 else -1,:]=False
            else:k[:,0 if shift==1 else -1]=False
            add|=k;acc+=np.roll(base,shift,axis=ax)*k[:,:,None];count+=k
        base[add]=acc[add]/count[add,None];covered|=add
    return save_texture(Image.fromarray(np.uint8(np.clip(base,0,255))),out)

def shoe_texture(source,out):
    src=Image.open(source).convert('RGB');src.thumbnail((1024,1024),Image.Resampling.LANCZOS)
    a=np.asarray(src.convert('L'),dtype=np.float32)
    tone=17+a*.12
    return save_texture(Image.fromarray(np.uint8(np.stack([tone*.95,tone,tone*1.10],axis=-1))),out)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('source',type=Path);parser.add_argument('textures',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    candidates=[]
    for f in sorted(args.source.glob('npc-*.whv.gz')):
        m,b=load(f);p=m['parts'][1];xyz,_,_,_=vertices(b,p)
        # Exclude short trousers / skirts; police uniforms use full-length trousers.
        if len(m['parts'])>=7 and xyz[:,1].min()<.15:
            candidates.append((f,m,b))
    women=[v for v in candidates if int(v[1]['id'][-3:])<51]
    men=[v for v in candidates if int(v[1]['id'][-3:])>=51]
    men=[men[i] for i in np.linspace(0,len(men)-1,25,dtype=int)]
    assert len(women)==25 and len(men)==25
    cloths={};shoes={};rows=[]
    for i,(f,m,b) in enumerate(women+men):
        source=m['id'];p=m['parts'][1];k=p['texture']
        if k not in cloths:cloths[k]=uniform_texture(args.textures/k,b,p,args.output)
        p['texture']=cloths[k];p['color']=[1.,1.,1.]
        p=m['parts'][2];k=p['texture']
        if k not in shoes:shoes[k]=shoe_texture(args.textures/k,args.output)
        p['texture']=shoes[k];p['color']=[1.,1.,1.]
        m['id']=f'police-{i:03d}';m['role']='police';m['sourceActor']=source
        header=json.dumps(m,separators=(',',':'),ensure_ascii=False).encode();header+=b' '*((-len(header))%4)
        raw=b'WHV3'+struct.pack('<I',len(header))+header+b
        target=args.output/(m['id']+'.whv.gz');target.write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
        rows.append(dict(id=m['id'],sourceActor=source,gender='female' if i<25 else 'male',triangles=sum(p['indices']//3 for p in m['parts']),scale=m['scale'],uniformTexture=m['parts'][1]['texture'],shoeTexture=m['parts'][2]['texture']))
        print(i,source,m['parts'][1]['texture'],flush=True)
    manifest={'version':3,'actors':rows,'animations':'motion.whv','count':50,'genderCounts':{'female':25,'male':25},'source':'Human V3 open human assets; original fictional dark-blue Wurst City police uniform textures.'}
    (args.output/'police-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print('50 variants generated',len(cloths),'uniforms',len(shoes),'shoe textures')
if __name__=='__main__':main()

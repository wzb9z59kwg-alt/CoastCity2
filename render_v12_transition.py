"""Orthographic data view, not a gameplay screenshot. Uses original terrain and asset widths."""
import argparse, json, math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from v12_source_geometry import load_mainland

def load(p):return json.loads(Path(p).read_text())

def render(base,terrain,before,after,output,bounds=(8700,-20000,20800,-4400)):
    catalog=load(base/'frontage/catalog.json')
    dims=np.array([[a['width'],a['depth']] for a in catalog])
    v,f=load_mainland(terrain)
    x0,z0,x1,z1=bounds
    width=1250;height=round(width*(z1-z0)/(x1-x0));ss=2
    W,H=width*ss,height*ss;scale=W/(x1-x0)
    def xy(xz):
        q=np.asarray(xz);return np.c_[(q[:,0]-x0)*scale,(z1-q[:,1])*scale]
    def polygon(draw,p,fill):
        draw.polygon([tuple(t) for t in p],fill=fill)
    # Shoreline and relief derive solely from terrain triangle coordinates.
    bg=Image.new('RGB',(W,H),(67,124,159));draw=ImageDraw.Draw(bg)
    tris=v[f];xmin=tris[:,:,0].min(1);xmax=tris[:,:,0].max(1);zmin=tris[:,:,2].min(1);zmax=tris[:,:,2].max(1)
    keep=(xmax>=x0)&(xmin<=x1)&(zmax>=z0)&(zmin<=z1)
    tris=tris[keep];normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12)
    normals*=np.where(normals[:,1]<0,-1,1)[:,None]
    shade=np.clip(normals@np.array([-.45,.85,-.26]),.25,1)
    heights=tris[:,:,1].mean(1)
    for tri,y,n in zip(tris,heights,shade):
        if y<=.3:continue
        color=np.array([72,91,60]) if y<190 else np.array([82,91,74])
        if y>700:color=np.array([112,111,102])
        if y<5:color=np.array([140,134,91])
        polygon(draw,xy(tri[:,[0,2]]),tuple(np.clip(color*(.72+.4*n),0,255).astype(int)))
    oldroads=load(base/'traffic-roads.json')['roads']
    m=load(base/'frontage/manifest.json')
    base_paths=[base/'frontage'/f['file'] for f in m['files']
                if x0-40<f['origin'][0]+512 and f['origin'][0]<x1+40 and
                z0-40<f['origin'][2]+512 and f['origin'][2]<z1+40]
    def roads(draw,roads):
        for r in roads:
            p=np.asarray(r['points'])[:,[0,2]]
            if p[:,0].max()<x0 or p[:,0].min()>x1 or p[:,1].max()<z0 or p[:,1].min()>z1:continue
            draw.line([tuple(a) for a in xy(p)],fill=(87,88,83),width=max(1,round((r['width']+r['sidewalk']*1.6)*scale)))
    def buildings(draw,paths):
        for path in paths:
            rr=np.array(load(path))
            if not len(rr):continue
            rr=rr[(rr[:,3]>x0-20)&(rr[:,3]<x1+20)&(rr[:,5]>z0-20)&(rr[:,5]<z1+20)]
            if not len(rr):continue
            d=dims[rr[:,0].astype(int)]/2;c=np.cos(rr[:,6]);sn=np.sin(rr[:,6])
            u=d[:,0,None]*[-1,1,1,-1];w=d[:,1,None]*[-1,-1,1,1]
            xx=rr[:,3,None]+c[:,None]*u+sn[:,None]*w;zz=rr[:,5,None]-sn[:,None]*u+c[:,None]*w
            pix=np.stack([(xx-x0)*scale,(z1-zz)*scale],-1)
            for i,coords in zip(rr[:,0].astype(int),pix):
                k=133+int((i*37)%57)
                polygon(draw,coords,(k+5,k+3,k-5))
    imgs=[]
    for delta in (before,after):
        image=bg.copy();d=ImageDraw.Draw(image);roads(d,oldroads)
        roads(d,load(delta/'roads.json')['roads'])
        buildings(d,base_paths);buildings(d,sorted(delta.glob('frontage-*.json')))
        imgs.append(image.resize((width,height),Image.Resampling.LANCZOS))
    title=Image.new('RGB',(2*width+32,height+122),(24,30,31));d=ImageDraw.Draw(title)
    def font(n,bold=False):
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',n)
    d.text((16,12),'WURST CITY V12 — Übergänge im Westen',font=font(30,True),fill=(240,244,241))
    d.text((16,56),'Vorher: starres Erweiterungsraster',font=font(23),fill=(207,217,208))
    d.text((width+24,56),'Neu: organische Straßenblöcke',font=font(23),fill=(207,217,208))
    for x,img in [(8,imgs[0]),(width+24,imgs[1])]:title.paste(img,(x,91))
    d.text((16,height+96),'Orthografische Kartendaten auf derselben verfügbaren V12-Stage3-Referenzbasis · keine Live-Spielaufnahme',font=font(17),fill=(185,199,192))
    title.save(output,optimize=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('terrain',type=Path);p.add_argument('before',type=Path);p.add_argument('after',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    render(a.base,a.terrain,a.before,a.after,a.output)

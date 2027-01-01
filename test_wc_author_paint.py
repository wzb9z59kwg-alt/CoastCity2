"""Authored multicolor paint remains distinct in actual source UV atlas, not per-car uniform recolor. Reflective fixed-paint route is retained."""
import gzip,json,numpy as np
from pathlib import Path
from PIL import Image
import server
r=json.loads(Path('wc_author_car_registry.json').read_text());dt=np.dtype([('pos','<i2',(3,)),('normal','i1',(3,)),('uv','<u2',(2,)),('tag','<u2')]);total=0
for k,v in r.items():
 if v.get('paintPolicy')!='source-fixed':continue
 rgba=np.asarray(Image.open('wc_newcar_'+k+'.webp').convert('RGBA'));pal=set()
 for l in ['near','mid']:
  b=gzip.decompress(Path('wc_newcar_'+k+'_uv_'+l+'.bin.gz').read_bytes());n=v['lods'][l]['triangles']*3;a=np.frombuffer(b,dtype=dt,count=n);a=a[a['tag']==300];assert len(a)>10,k
  ij=np.clip(np.floor(a['uv'].astype(float)*1024/65535).astype(int),0,1023);pix=rgba[ij[:,1],ij[:,0]];assert (pix[:,3]==128).all(),(k,l,'source fixed paint alpha changed');pal.update(tuple(x) for x in pix[:,:3]);total+=len(a)
 assert len(pal)>=min(2,len(v['sourcePaintPalette'])),(k,'distinct authored paint vanished')
 print(k,'distinct fixed source paint texels',len(pal))
for src in [server.HTML,server.PEACEFUL_HTML]:
 assert b'sourceFixedPaint?0.:1.' in src and b'sourceFixedPaint?1.:mask' in src and b'ivRw=.45*max(' in src
print('PASS fixed source paint, real atlas texture sampling and reflective shader route',total,'source paint vertices')

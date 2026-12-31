from pathlib import Path
import numpy as np,json
from PIL import Image
p=Path(__file__).parent;m=json.loads((p/'wc_tower_bake_manifest.json').read_text())
for version,dim,size,pad in [('v4',4096,1024,12),('v4m',2048,512,6)]:
 A=Image.open(p/f'wc_photo_albedo_{version}.jpg');B=Image.open(p/f'wc_photo_normal_rough_{version}.jpg')
 assert A.size==B.size==(dim,dim)
 for i,(fam,var) in enumerate([(a,b) for a in ('urban','factory') for b in ('01','02')]):
  cell=11+i;x=(cell%4)*size;y=(cell//4)*size
  glass=np.array(Image.open(p/f'{fam}_{var}_glass_mask.png').resize((size-pad*2,size-pad*2),Image.Resampling.BOX))>=128
  a=np.array(A.crop((x+pad,y+pad,x+size-pad,y+size-pad)));n=np.array(B.crop((x+pad,y+pad,x+size-pad,y+size-pad)))
  got=n[:,:,2]<31
  iou=(got&glass).sum()/(got|glass).sum();miss=np.mean(~got[glass]);false=np.mean(got[~glass])
  assert iou>.94 and miss<.06 and false<.02,(version,fam,var,iou,miss,false)
  assert np.median(a[glass])<25 and np.median(a[~glass])>45
  assert m['tiles'][str(cell)]['coveredPixelFraction']>.999 and m['tiles'][str(cell)]['sourceTriangleCounts']
  print(version,fam,var,'glass-mask IoU',round(float(iou),4),'miss',round(float(miss),4),'false',round(float(false),4),'dark day glass median',np.median(a[glass]))
print('PASS source atlas dimensions, actual original glass raster mask survives both JPEG desktop/mobile, real dark glass and opaque source material.')

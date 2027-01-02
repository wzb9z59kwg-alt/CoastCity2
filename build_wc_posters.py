"""Build a small atlas of rights-cleared original LOC posters and fictional decals.
Source URLs point only at the selected Free to Use and Reuse public-domain gallery assets.
"""
from pathlib import Path
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
import urllib.request, json, hashlib, random, math
from PIL import Image,ImageDraw,ImageFont,ImageEnhance
HERE=Path(__file__).parent
COL='https://www.loc.gov/free-to-use/'
BASE='https://www.loc.gov/static/portals/free-to-use/public-domain/'
META=[('Swim for health in safe and pure pools','poster-parade/3.jpg','cph.3b48996'),('More courtesy','poster-parade/4.jpg','cph.3f05627'),('Milk: Energy food','poster-parade/5.jpg','cph.3f05653'),('Patin-bicyclette','poster-parade/16.jpg','cph.3g13915'),('Keep your teeth clean','poster-parade/28.jpg','ppmsca.38343'),('Yellowstone National Park','poster-parade/26.jpg','ppmsca.13399'),('Grand Canyon National Park','travel-posters/13397u.jpg','ppmsca.13397'),('Zion National Park','travel-posters/13400u.jpg','ppmsca.13400')]
def load(row):
 title,file,record=row;u=BASE+file
 for k in range(2):
  try:
   data=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=15).read();im=Image.open(BytesIO(data)).convert('RGBA');return row,data,im
  except Exception as e: err=e
 raise err
atlas=Image.new('RGBA',(1024,1024));manifest=[]
random.seed(8724)
def put(im,kind,title,source=None):
 index=len(manifest);im.thumbnail((238,238),Image.Resampling.LANCZOS);w,h=im.size;x=(index%4)*256+(256-w)//2;y=(index//4)*256+(256-h)//2
 atlas.paste(im,(x,y));m=dict(index=index,title=title,kind=kind,width=w,height=h,uv=[(x+.5)/1024,(y+.5)/1024,(x+w-.5)/1024,(y+h-.5)/1024]);m.update(source or {'rights':'Original fictional artwork created for this game'});manifest.append(m)
with ThreadPoolExecutor(max_workers=4) as ex: results=list(ex.map(load,META))
for (title,file,record),data,im in results:
 # Retain exact artwork and aspect. Sparse dirt/faded edge and tiny peeled corner
 # are explicit derivative edits of public-domain image, not new source claims.
 im.thumbnail((238,238),Image.Resampling.LANCZOS);im=ImageEnhance.Color(im).enhance(.89);w,h=im.size
 d=ImageDraw.Draw(im,'RGBA');rand=random.Random(record)
 for i in range(35):
  x=rand.randrange(w);y=rand.randrange(h);r=rand.choice([0,1,1,2]);d.ellipse((x-r,y-r,x+r,y+r),fill=(59,46,34,rand.randint(12,48)))
 # A few naturally torn paper triangles; leave the central artwork readable.
 for _ in range(rand.randrange(1,4)):
  x=rand.randrange(w);side=rand.choice([0,h-1]);dy=rand.randrange(3,10);dx=rand.randrange(2,8)
  d.polygon([(x-dx,side),(x+dx,side),(x,side+(dy if side==0 else -dy))],fill=(0,0,0,0))
 put(im,'archive',title,dict(collection=COL+file.split('/')[0]+'/',record='https://www.loc.gov/resource/'+record+'/',image=BASE+file,rights='Library of Congress Free to Use and Reuse, public-domain gallery',source_sha256=hashlib.sha256(data).hexdigest(),editing='resized, modest fading, paper wear and peeling'))
font='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-BoldOblique.ttf'
def graffiti(text,col,seed):
 rand=random.Random(seed);im=Image.new('RGBA',(238,120));d=ImageDraw.Draw(im);f=ImageFont.truetype(font,46 if len(text)<8 else 32);box=d.textbbox((0,0),text,font=f);w=box[2]-box[0];y=28
 d.text(((238-w)//2+2,y+2),text,font=f,fill=(10,12,15,190),stroke_width=2,stroke_fill=(10,12,15,110));d.text(((238-w)//2,y),text,font=f,fill=(*col,230),stroke_width=1,stroke_fill=(*col,110))
 for i in range(170):
  x=rand.randrange(12,226);q=rand.randrange(22,96)
  if rand.random()<.30:d.point((x,q),fill=(*col,rand.randint(20,105)))
 for i in range(4):
  x=rand.randrange(25,210);d.line((x,65,x+rand.choice([-1,0,1]),rand.randrange(71,104)),fill=(*col,130),width=1)
 return im
for i,(txt,col) in enumerate([('SV CREW',(154,34,45)),('KEIN PLAN',(44,96,116)),('MIST!',(35,33,37)),('SCHEISS TAG',(109,81,48))]):put(graffiti(txt,col,91+i),'graffiti',txt)
for i,(txt,bg) in enumerate([('SAN\nVELORA',(29,78,101)),('RAD\nTREFF',(154,101,44)),('LUNA\nLIVE',(91,42,99)),('KEEP IT\nCLEAN',(39,112,79))]):
 im=Image.new('RGBA',(164,116));d=ImageDraw.Draw(im);d.rounded_rectangle((4,4,159,111),radius=10,fill=(*bg,255),outline=(215,208,184,255),width=4);f=ImageFont.truetype(font,28);bbox=d.multiline_textbbox((0,0),txt,font=f,spacing=0,align='center');d.multiline_text(((164-(bbox[2]-bbox[0]))/2, (116-(bbox[3]-bbox[1]))/2-bbox[1]),txt,font=f,fill=(239,230,202,255),spacing=0,align='center');d.polygon([(151,110),(160,96),(160,112)],fill=(0,0,0,0));put(im,'sticker',txt.replace('\n',' '))
atlas.save(HERE/'wc_city_posters_v1.webp',quality=84,method=6,alpha_quality=100)
(HERE/'wc_city_posters_manifest.json').write_text(json.dumps({'schema':'wc-city-posters-v1','atlas':'wc_city_posters_v1.webp','size':[1024,1024],'sha256':hashlib.sha256((HERE/'wc_city_posters_v1.webp').read_bytes()).hexdigest(),'sources':manifest},ensure_ascii=False,indent=2)+'\n')
print('atlas',len(manifest),(HERE/'wc_city_posters_v1.webp').stat().st_size)

"""Create the female main-character pack from the existing CC0 rig; keep all civilians intact."""
from pathlib import Path
import gzip, json, struct, hashlib, io
from PIL import Image
import numpy as np
def build_lina(out):
    out=Path(out)
    src=out/'npc-000.whv.gz'
    raw=gzip.decompress(src.read_bytes());magic,length=struct.unpack_from('<4sI',raw)
    assert magic==b'WHV3'
    meta=json.loads(raw[8:8+length]);binary=raw[8+length:]
    assert meta['id']=='npc-000' and len(meta['parts'])>=7
    # Keep jeans, skin, shoes and hair textures unchanged. Distinct burgundy shirt
    # uses the original garment UV map, preserving fabric details and seams.
    original=out/meta['parts'][1]['texture']
    image=Image.open(original).convert('HSV')
    arr=np.array(image);h,s,v=np.moveaxis(arr,-1,0);H,W=h.shape
    yy,xx=np.ogrid[:H,:W]
    shirt=(yy<H*.44)|((xx>W*.73)&(yy>H*.57))
    blue=(h>=120)&(h<=175)&(s>50)&shirt
    arr[...,0][blue]=235
    arr[...,1][blue]=np.minimum(220,s[blue])
    arr[...,2][blue]=(v[blue].astype(np.float32)*.92).astype('uint8')
    edited=Image.fromarray(arr,'HSV').convert('RGB');buf=io.BytesIO();edited.save(buf,format='JPEG',quality=90,optimize=True)
    data=buf.getvalue();name=hashlib.sha256(data).hexdigest()[:16]+'.jpg';(out/name).write_bytes(data)
    # Substitute a compatible original hairstyle with a clear face. The civilian
    # source has the same head topology (4.5 mm RMS), so the shared rig stays intact.
    alt=gzip.decompress((out/'npc-042.whv.gz').read_bytes());_,altlen=struct.unpack_from('<4sI',alt)
    altmeta=json.loads(alt[8:8+altlen]);altbin=alt[8+altlen:]
    hair=dict(altmeta['parts'][3]);vertices=altbin[hair['offset']:hair['offset']+hair['vertices']*32];indices=altbin[hair['indexOffset']:hair['indexOffset']+hair['indices']*2]
    hair['offset']=len(binary);binary+=vertices
    hair['indexOffset']=len(binary);binary+=indices
    binary+=b'\0'*((-len(binary))%4);meta['parts'][3]=hair
    meta['id']='lina';meta['parts'][1]['texture']=name
    header=json.dumps(meta,separators=(',',':'),ensure_ascii=False).encode();header+=b' '*((-len(header))%4)
    (out/'lina.whv.gz').write_bytes(gzip.compress(struct.pack('<4sI',b'WHV3',len(header))+header+binary,compresslevel=5,mtime=0))
    manifest=json.loads((out/'manifest.json').read_text())
    row=next(r for r in manifest['actors'] if r['id']=='npc-000')
    row={**row,'id':'lina','mainCharacter':True,'name':'Lina','triangles':sum(p['indices']//3 for p in meta['parts'])}
    already=any(r['id']=='lina' for r in manifest['actors'])
    male=next(r for r in manifest['actors'] if r['id']=='milo')
    male={**male,'name':'Jannick','mainCharacter':True}
    if {a.get('id') for a in manifest.get('mainCharacters',[])}=={'michael','niko','claude'}:
        # A standalone refresh of the legacy female asset must not reset the menu.
        row['mainCharacter']=False
        manifest['actors']=[r for r in manifest['actors'] if r['id']!='lina']+[row]
    else:
        manifest['actors']=[male,row]+[r for r in manifest['actors'] if r['id'] not in ('milo','lina')]
        manifest['mainCharacters']=[{'id':'jannick','name':'Jannick','type':'human','asset':'milo'},{'id':'lina','name':'Lina','type':'human','asset':'lina'}]
    manifest['textures']=len({p.name for p in out.glob('*.png')}|{p.name for p in out.glob('*.jpg')}) if len(list(out.glob('*.jpg')))+len(list(out.glob('*.png')))>20 else manifest['textures']+(0 if already else 1)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    print('Lina',name,row)
if __name__=='__main__':
    import sys
    build_lina(sys.argv[1])

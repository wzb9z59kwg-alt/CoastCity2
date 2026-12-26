"""Index all audited placement rows into independent, deterministic world chunks."""
import argparse,json,math,hashlib,collections
from pathlib import Path

def build(stage2,stage3,out):
    out.mkdir(parents=True,exist_ok=True)
    catalog=json.loads((stage2/'packs/v12-packed-catalog.json').read_text())
    base=json.loads((stage2/'v12-frontage.json').read_text())['placements']
    rows=base[:]
    for p in sorted((stage3/'density').glob('batch-*.json')):rows.extend(json.loads(p.read_text())['placements'])
    audit=json.loads((stage3/'density-audit.json').read_text());assert len(rows)==audit['placements']
    assert len(catalog)==500 and len({a['id'] for a in catalog})==500
    chunks=collections.defaultdict(list);counts=collections.Counter();max_radius=0
    for p in rows:
        assert len(p)==12 and all(math.isfinite(x) for x in p) and int(p[0])==p[0] and 0<=p[0]<len(catalog)
        a=catalog[int(p[0])];counts[a['kind']]+=1;max_radius=max(max_radius,math.hypot(a['width'],a['depth'])/2)
        chunks[math.floor(p[3]/512),math.floor(p[5]/512)].append(p)
    assert counts==audit['counts']
    entries=[]
    for (x,z),rr in sorted(chunks.items()):
        name=f'frontage-{x}-{z}.json';b=json.dumps(rr,separators=(',',':'),allow_nan=False).encode();(out/name).write_bytes(b)
        entries.append(dict(key=f'{x},{z}',file=name,origin=[x*512,0,z*512],count=len(rr),sha256=hashlib.sha256(b).hexdigest()))
    (out/'catalog.json').write_text(json.dumps(catalog,separators=(',',':')))
    report=dict(tileSize=512,placements=len(rows),maxAssetRadius=max_radius,counts=dict(counts),files=entries)
    (out/'manifest.json').write_text(json.dumps(report,separators=(',',':')))
    assert sum(e['count'] for e in entries)==len(rows)
    print(dict(placements=len(rows),chunks=len(entries),counts=dict(counts),maxAssetRadius=max_radius))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage2',type=Path);p.add_argument('stage3',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.stage2,a.stage3,a.out)

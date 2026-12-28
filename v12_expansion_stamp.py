"""Stamp deterministic expansion output with source and data fingerprints."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('terrain',type=Path);p.add_argument('delta',type=Path);a=p.parse_args();m=a.delta/'manifest.json';r=json.loads(m.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r.update(baseCatalogSha256=sha(a.base/'frontage/catalog.json'),baseRoadsSha256=sha(a.base/'traffic-roads.json'),baseFrontageSha256=sha(a.base/'frontage/manifest.json'),roadsSha256=sha(a.delta/'roads.json'),terrainSha256=sha(a.terrain))
for f in r['files']:f['sha256']=sha(a.delta/f['file'])
m.write_text(json.dumps(r,separators=(',',':')))

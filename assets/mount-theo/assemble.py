#!/usr/bin/env python3
"""Reassemble the exact original textured GLB. No external dependencies."""
from pathlib import Path
import hashlib,json,sys
root=Path(__file__).resolve().parent
m=json.loads((root/'manifest.json').read_text())
target=Path(sys.argv[1]) if len(sys.argv)>1 else root/m['name']
if target.exists():
    raise SystemExit(f'Output already exists: {target}')
parts=[]
for i,p in enumerate(m['parts']):
    if p['file']!=f'Alpenberg_2400hm.glb.part{i:02d}':raise ValueError('Bad part name')
    b=(root/p['file']).read_bytes()
    if len(b)!=p['bytes'] or hashlib.sha256(b).hexdigest()!=p['sha256']:raise ValueError(f'Corrupt part: {p["file"]}')
    parts.append(b)
raw=b''.join(parts)
if len(raw)!=m['bytes'] or hashlib.sha256(raw).hexdigest()!=m['sha256']:raise ValueError('Invalid original GLB')
target.write_bytes(raw)
print(target, len(raw), m['sha256'])

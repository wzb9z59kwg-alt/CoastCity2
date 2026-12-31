"""Read-only precomputed wall slice map. Runtime uses stdlib only."""
from pathlib import Path
import functools,gzip,json
@functools.lru_cache(maxsize=1)
def _load():
    path=Path(__file__).with_name('wc_facility_colliders.json.gz')
    with gzip.open(path,'rt') as f:d=json.load(f)
    if d['schema']!='wc-facility-wall-slices-v1':raise ValueError('bad wall slice schema')
    return d['tiles']
def walls_for(z,x,y):
    return _load().get(f'{x}/{y}',[]) if z==14 else []

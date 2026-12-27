"""Keep complete signals at important junctions, never scattered isolated poles.
Input is the audited sidewalk-position output of v12_signal_layout.py.
The manifest is authoritative for both rendering and right-of-way.
"""
import argparse, collections, json, math, re
from pathlib import Path
SIZE=512
MIN_SPACING=110.0

def filter_signals(roadsfile, source, out, spacing=MIN_SPACING):
    if not math.isfinite(spacing) or spacing<50: raise ValueError('Invalid signal spacing')
    roads=json.loads(roadsfile.read_text())['roads']; nodes=collections.defaultdict(list); pos={}
    for r in roads:
        for k,p in ((r['a'],r['points'][0]),(r['b'],r['points'][-1])):
            nodes[k].append(r);pos[k]=(p[0],p[2])
    old=json.loads((source/'manifest.json').read_text()); by=collections.defaultdict(list)
    for f in old['files']:
        if not re.fullmatch(r'signals--?\d+--?\d+\.json',f['file']):raise ValueError('Invalid signal tile filename')
        rows=json.loads((source/f['file']).read_text()); assert len(rows)==f['count']
        for row in rows:
            node,edge,x,y,z,yaw=row
            assert all(math.isfinite(v) for v in row) and node in nodes and edge in {r['id'] for r in nodes[node]}
            assert f['key']==f'{math.floor(x/SIZE)},{math.floor(z/SIZE)}'
            by[node].append(row)
    candidates=[]; incomplete=0
    for node,arcs in nodes.items():
        main=sum(r['lanes']==4 for r in arcs)
        if len(arcs)<3 or not main: continue
        ids=[r[1] for r in by[node]]
        if len(ids)!=len(set(ids)) or set(ids)!={r['id'] for r in arcs}: incomplete+=1;continue
        candidates.append((-main,-len(arcs),node))
    selected=[];grid=collections.defaultdict(list);chunks=collections.defaultdict(list);near_rejected=0
    for _,_,node in sorted(candidates):
        x,z=pos[node];ix,iz=math.floor(x/spacing),math.floor(z/spacing)
        if any(math.hypot(x-u,z-v)<spacing for i in range(ix-1,ix+2) for j in range(iz-1,iz+2) for u,v in grid[i,j]):near_rejected+=1;continue
        grid[ix,iz].append((x,z));selected.append(node)
        for row in by[node]:chunks[math.floor(row[2]/SIZE),math.floor(row[4]/SIZE)].append(row)
    out.mkdir(parents=True,exist_ok=True);files=[]
    for (x,z),rows in sorted(chunks.items()):
        name=f'signals-{x}-{z}.json';(out/name).write_text(json.dumps(rows,separators=(',',':'),allow_nan=False));files.append(dict(file=name,key=f'{x},{z}',origin=[x*SIZE,0,z*SIZE],count=len(rows)))
    placed=sum(f['count'] for f in files)
    report=dict(tileSize=SIZE,policyVersion=1,minSpacingM=spacing,controlledNodes=sorted(selected),controlledJunctions=len(selected),expectedApproaches=placed,placed=placed,missing=0,footprintRadius=old['footprintRadius'],sourcePlaced=old['placed'],incompleteMajorJunctions=incomplete,nearbyJunctionsRejected=near_rejected,files=files)
    (out/'manifest.json').write_text(json.dumps(report,separators=(',',':')));(out/'missing.json').write_text('[]');
    if source.resolve()==out.resolve():
        keep={f['file'] for f in files}
        for f in old['files']:
            if f['file'] not in keep:(out/f['file']).unlink(missing_ok=True)
    print({k:v for k,v in report.items() if k not in ('files','controlledNodes')});return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('roads',type=Path);p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();filter_signals(a.roads,a.source,a.out)

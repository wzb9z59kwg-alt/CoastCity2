"""Evaluate candidate asphalt repairs, keeping them separate from playable paving."""
import argparse,contextlib,io,json,concurrent.futures
from pathlib import Path
from v12_slope_pilot import solve

def job(item):
 src,out=item
 try:
  with contextlib.redirect_stdout(io.StringIO()):r=solve(src,out)
  return r or {'file':src.name,'solved':False,'reason':'fixed-boundary non-lowering constraints infeasible'}
 except Exception as e:return {'file':src.name,'solved':False,'reason':repr(e)}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('paving',type=Path);p.add_argument('affected',type=Path);p.add_argument('out',type=Path);p.add_argument('--limit',type=int,default=30);p.add_argument('--workers',type=int,default=2);a=p.parse_args();rows=sorted(json.loads(a.affected.read_text()),key=lambda x:-x['max'])[:a.limit];a.out.mkdir(parents=True,exist_ok=True)
 with concurrent.futures.ProcessPoolExecutor(a.workers) as pool:r=list(pool.map(job,[(a.paving/q['file'],a.out) for q in rows]))
 good=[x for x in r if x['solved']];report=dict(candidates=len(r),solved=len(good),unsolved=len(r)-len(good),oldOver30=sum(x['oldOver30'] for x in good),newOver30=sum(x['newOver30'] for x in good),oldOver15=sum(x['oldOver15'] for x in good),newOver15=sum(x['newOver15'] for x in good),maxRaise=max((x['maxRaise'] for x in good),default=0),results=r,scope='Asphalt-only experimental candidates, NOT installed in runtime.');(a.out/'batch-report.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='results'})

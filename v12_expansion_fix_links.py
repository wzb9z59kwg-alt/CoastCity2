import argparse, json, numpy as np
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('base',type=Path);parser.add_argument('delta',type=Path);args=parser.parse_args();root=args.base;p=args.delta/'roads.json';m=args.delta/'manifest.json'
r=json.loads(p.read_text())['roads'];old=json.loads((root/'traffic-roads.json').read_text())['roads'];on={}
for q in old:on[q['a']]=q['points'][0];on[q['b']]=q['points'][-1]
links=0;worst=0
for q in r:
 if q['b'] not in on:continue
 a=np.array(q['points']);delta=on[q['b']][1]-a[-1,1];a[:,1]+=np.linspace(0,delta,len(a));a[-1]=on[q['b']];slope=np.max(abs(np.diff(a[:,1]))/np.linalg.norm(np.diff(a[:,[0,2]],axis=0),axis=1));worst=max(worst,slope);q['points']=a.tolist();links+=1
assert worst<=.15, worst
p.write_text(json.dumps({'roads':r},separators=(',',':')));report=json.loads(m.read_text());report['linksMaxGrade']=float(worst);report['connectionsHeightMatched']=links;m.write_text(json.dumps(report,separators=(',',':')));print('Matched',links,'connections, max grade',worst)

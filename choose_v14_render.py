import gzip,json,numpy as np,math
from scipy.spatial import cKDTree
import wc_world_data as w
j=json.load(gzip.open('wc_world_v14.json.gz'));f=json.load(gzip.open('wc_world_frontages.json.gz'));rows=np.array(j['rows']+f['rows']);roads=np.array(j['roads']);r=roads[:,:2]/100;R=roads[:,3:5]/100;mid=(r+R)/2;delta=R-r;L=np.linalg.norm(delta,axis=1);tree=cKDTree(rows[:,1:3]/100);candidates=np.flatnonzero((L>12)&(roads[:,6]>680)&(roads[:,6]<1500)&(roads[:,7]==0)&(mid[:,0]>-12000)&(mid[:,0]<3000)&(mid[:,1]>-13000)&(mid[:,1]<13000));print('candidates',len(candidates))
from collections import Counter
deg=Counter(map(tuple,roads[roads[:,7]==0,:2]));deg.update(map(tuple,roads[roads[:,7]==0,3:5]))
best=None
for i in candidates:
 for sign in (-1,1):
  end=tuple(roads[i,3:5] if sign==1 else roads[i,:2])
  if deg[end]<3:continue
  d=delta[i]/L[i]*sign;n=np.array([-d[1],d[0]]);p=np.array(end)/100-d*min(13,L[i]*.80)+n*(roads[i,6]/200-1.10)
  b=rows[tree.query_ball_point(p,120),1:3]/100-p
  u=b@d;v=b@n+roads[i,6]/200-1.10
  sel=(u>0)&(u<90);left=np.sum(sel&(v>5)&(v<32));right=np.sum(sel&(v<-5)&(v>-32))
  if min(left,right)<3:continue
  num=np.sum(np.linalg.norm(b,axis=1)<85);score=min(left,right)*5+num*1.1+deg[end]*5
  if best is None or score>best[0]:best=(score,i,p,d,left,right)
_,i,p,d,l,r=best;print('SELECT',best,roads[i]);world=w.world();ts=[]
for x in range(math.floor((p[0]-220)/512),math.floor((p[0]+220)/512)+1):
 for z in range(math.floor((p[1]-220)/512),math.floor((p[1]+220)/512)+1):ts.append(world.tile(14,x,z))
json.dump({'camera':p.tolist(),'direction':d.tolist(),'tiles':ts,'metadata':{'assets':world.assets,'airport':world.airport,'landmarks':world.landmarks}},open('v14_render_tiles.json','w'))

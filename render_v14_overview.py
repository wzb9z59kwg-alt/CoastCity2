import json,gzip,matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt,numpy as np
from matplotlib.collections import PolyCollection,LineCollection
from matplotlib.patches import Ellipse
from matplotlib import patheffects as pe
from pathlib import Path
R=Path(__file__).parent;j=json.load(gzip.open(R/'wc_world_v14.json.gz')); f,a=plt.subplots(figsize=(16,12.8),facecolor='#153445');a.set_facecolor('#153445');f.subplots_adjust(0,0,1,1)
land=np.array(j['land'])/100
# Real original map polygons, not an invented reference image.
a.add_collection(PolyCollection(land,facecolor='#91a77a',edgecolor='none',antialiased=False));r=np.array(j['roads']);paths=np.stack((r[:,[0,1]],r[:,[3,4]]),axis=1)/100
for k in range(3):
 mask=r[:,-1]==k;a.add_collection(LineCollection(paths[mask],colors=['#e6dcba','#d8c6a0','#b6c1b6'][k],linewidths=[.28,.65,.90][k],alpha=.95))
h=np.array(j['rows']+json.load(gzip.open(R/'wc_world_frontages.json.gz'))['rows']);meta=j['meta'];w=np.array([i[2] for i in meta])[h[:,0]]*h[:,4]/10000;d=np.array([i[4] for i in meta])[h[:,0]]*h[:,5]/10000;xc=h[:,1]/100;zc=h[:,2]/100;theta=h[:,3]/100000;c=np.cos(theta);s=np.sin(theta);dx=np.stack([-w,w,w,-w],1)/2;dz=np.stack([-d,-d,d,d],1)/2;pol=np.stack([xc[:,None]+c[:,None]*dx+s[:,None]*dz,zc[:,None]-s[:,None]*dx+c[:,None]*dz],axis=2)
palette=['#a25e47','#b8a079','#bcb7a1','#839ca3','#a67b57','#bbb47d','#99a083','#b27f70','#a3a09b','#c0a184']; colors=np.array([palette[((int(i)+1)*2654435761&0xffffffff)%10] for i in h[:,0]])
a.add_collection(PolyCollection(pol+np.array([9.,15.]),facecolor='#30483d',edgecolor='none',alpha=.25,antialiased=False));a.add_collection(PolyCollection(pol,facecolor=colors,edgecolor='none',antialiased=False))
# Proposed additions on the actual island map. Each connection is rendered at its true position.
for A,B in [((15000,-6285.71),(15000,-8050)),((16653.85,-2133.33),(18290,-2133.33))]:a.plot([A[0],B[0]],[A[1],B[1]],color='#f3dd91',lw=.8)
for xy,wh,col in [((15000,-8200),(460,300),'#d0bb64'),((18600,-2133.33),(620,400),'#dfc99e')]:a.add_patch(Ellipse(xy,*wh,facecolor=col,edgecolor='#514e42',lw=.6,zorder=6))
# Airport tile extent as the previously integrated footprint.
a.add_patch(plt.Rectangle((13461-780,10095-1900),1560,3800,fc='#9da49b',ec='#d5d9cd',lw=.5,alpha=.95));a.plot([13461-240,13461-240],[10095-1700,10095+1700],color='#4e5759',lw=1.5)
def label(s,xy,offset):
 a.annotate(s,xy,xytext=offset, textcoords='offset points',color='white',fontsize=11,weight='medium',arrowprops=dict(arrowstyle='-',color='#ffffff',lw=.8),path_effects=[pe.withStroke(linewidth=2.5,foreground='#153445')])
label('Stuntpark',(15000,-8200),(20,30));label('Hafen',(18600,-2133.33),(25,12));label('Flughafen V4',(13461,10095),(30,14));a.text(-23800,-18500,'WURST CITY',fontsize=32,weight='bold',color='#f0e9ce',va='top');a.text(-23800,-16700,'V14 · 50 × 40 km · Original-Kartendaten',fontsize=14,color='#d0dacc',va='top');a.text(-23800,-15300,'293.201 Gebaeude · 84.226 Original-Strassenabschnitte',fontsize=10,color='#d0dacc',va='top');a.plot([-23600,-18600],[18600,18600],color='white',lw=2);a.text(-21100,18600,'5 km',color='white',ha='center',fontsize=10);a.set_xlim(-25000,25000);a.set_ylim(20000,-20000);a.set_aspect('equal');a.axis('off');f.savefig(R/'Wurst_City_V14_Gesamtkarte_Materialien.png',dpi=180,facecolor=f.get_facecolor())

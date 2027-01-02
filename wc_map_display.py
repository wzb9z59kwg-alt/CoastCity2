"""Map-only cartography and heading-up presentation; no source geography changes."""
from pathlib import Path
def classic(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError(('classic heading map anchor',a,source.count(a)))
  source=source.replace(a,b,1)
 one(b'right=-Math.cos(a)*dx+Math.sin(a)*dz;',b'right=Math.cos(a)*dx-Math.sin(a)*dz;')
 one(b'const x=W-17,y=17,nx=Math.sin(a),ny=-Math.cos(a);',b'const nx=-Math.sin(a),ny=-Math.cos(a),r=Math.min((W/2-15)/Math.max(1e-8,Math.abs(nx)),(H/2-15)/Math.max(1e-8,Math.abs(ny))),x=W/2+nx*r,y=H/2+ny*r;')
 one(b"ctx.fillText('N',x+nx*8,y+ny*8);",b"ctx.fillText('N',x,y);")
 return source
def geo(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError(('geographic map anchor',a[:100],source.count(a)))
  source=source.replace(a,b,1)
 one(b'const mapCache=new WeakMap();let mapRaf=0;',Path(__file__).with_name('wc_map_display.js').read_bytes()+b'\nconst mapCache=new WeakMap();let mapRaf=0,wcMapSeen=false;\nfunction wcMapCity(c){const d=wcLocalMetadata?.overviewMap;if(!d)return mapReset(c);Object.assign(mapView,wcMapDisplay.view(c.width,c.height,wcMapDisplay.bounds([d.land[0]]),d.airportBounds?.18:.03));}\n')
 one(b'function mapFit(c){return Math.min(',b'function mapFit(c){const d=wcNewCity&&wcLocalMetadata?.overviewMap;if(d)return wcMapDisplay.fit(c.width,c.height,wcMapDisplay.bounds(d.land));return Math.min(')
 one(b'function mapReset(c){mapView.x=',b'function mapReset(c){const d=wcNewCity&&wcLocalMetadata?.overviewMap;if(d){Object.assign(mapView,wcMapDisplay.view(c.width,c.height,wcMapDisplay.bounds(d.land)));return;}mapView.x=')
 one(b"const g=c.getContext('2d'),W=c.width,H=c.height,p=roomAt?roomAt.door:car||player;",b"const g=c.getContext('2d'),p=roomAt?roomAt.door:car||player;let W=c.width,H=c.height;")
 one(b'if(!p)return;if(!mini&&mapView.zoom<mapFit(c))mapReset(c);',b'if(!p)return;if(wcNewCity&&!mini&&c.clientWidth&&c.clientHeight){const dpr=Math.min(2,devicePixelRatio||1),w=Math.max(1,Math.round(c.clientWidth*dpr)),h=Math.max(1,Math.round(c.clientHeight*dpr));if(c.width!==w||c.height!==h){const scale=Math.min(w/c.width,h/c.height);c.width=W=w;c.height=H=h;mapView.zoom*=scale;}}if(wcNewCity&&!mini&&!wcMapSeen&&wcLocalMetadata?.overviewMap){wcMapSeen=true;wcMapCity(c);}if(!mini&&mapView.zoom<mapFit(c))mapReset(c);')
 one(b'pr=(x,z)=>[W/2+(x-center.x)*k,H/2+(z-center.z)*k];g.fillStyle=',b'heading=Number.isFinite(p.a)?p.a:Number.isFinite(player?.a)?player.a:0,rotating=mini,pr=(x,z)=>wcMapDisplay.point(x,z,center,heading,k,W,H,rotating);if(mini||!wcNewCity||!wcMapDisplay.paint(g,c,wcLocalMetadata?.overviewMap,center,k,heading,rotating,mini)){g.fillStyle=')
 one(b"g.drawImage(rasterTile(t),a[0],a[1],d[0]-a[0],d[1]-a[1]);",b"if(rotating){g.save();g.translate(W/2,H/2);g.rotate(Math.PI+heading);g.translate(-W/2,-H/2);g.drawImage(rasterTile(t),W/2+(b[0]-center.x)*k,H/2+(b[1]-center.z)*k,(b[2]-b[0])*k,(b[3]-b[1])*k);g.restore();}else g.drawImage(rasterTile(t),a[0],a[1],d[0]-a[0],d[1]-a[1]);")
 # Unrotated corner test must not cull a rotated tile.
 one(b'if(d[0]<0||d[1]<0||a[0]>W||a[1]>H)continue;',b'if(!rotating&&(d[0]<0||d[1]<0||a[0]>W||a[1]>H))continue;')
 one(b'if(wcNewCity)wcGeoNavPaint(g,pr,p,mini);',b'}if(mini){const n=pr(center.x,center.z-100);wcMapDisplay.north(g,W,H,n[0]-W/2,n[1]-H/2);}if(wcNewCity)wcGeoNavPaint(g,pr,p,mini);')
 one(b'dx=Math.sin(heading),dy=Math.cos(heading),len=mini?8:10,',b'dx=rotating?0:Math.sin(heading),dy=rotating?-1:Math.cos(heading),len=mini?8:10,')
 one(b'const overviewButton=document.createElement(\'button\');',b'if(wcNewCity){const cityButton=document.createElement(\'button\');cityButton.textContent=\'Stadtkarte\';cityButton.onclick=()=>{if(activated){wcMapCity(mapCanvas);scheduleMap();}};$g(\'mapbar\').prepend(cityButton);}const overviewButton=document.createElement(\'button\');')
 return source

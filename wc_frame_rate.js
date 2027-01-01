// Count only successful game-render submissions, over actual monotonic time.
// This is not a GPU-present/display refresh measurement. Long stalls are
// reflected immediately, not averaged with clamped gameplay simulation dt.
function wcRenderRateMeter(windowMs=1500,minMs=250){
 const times=[];let rate=null;
 function reset(){times.length=0;rate=null;}
 function read(now){
  if(!times.length||!Number.isFinite(now))return null;
  const gap=Math.max(0,now-times[times.length-1]);
  if(gap>=minMs)return Math.min(rate??Infinity,1000/Math.max(1,gap));
  return rate;
 }
 function complete(now){
  if(!Number.isFinite(now)){reset();return null;}
  if(times.length&&now<=times[times.length-1]){reset();}
  const delta=times.length?now-times[times.length-1]:0;times.push(now);
  // Keep the sample immediately before the cutoff to include the preceding
  // stall and guarantee a useful estimate even when only one frame arrives.
  while(times.length>2&&times[1]<=now-windowMs)times.shift();
  while(times.length>512)times.shift();
  const elapsed=now-times[0];
  rate=times.length>1&&elapsed>=minMs?(times.length-1)*1000/elapsed:null;
  if(delta>=minMs)rate=Math.min(rate??Infinity,1000/delta);
  return rate;
 }
 // Compute diagnostics only on demand; no extra sorting in the render loop.
 function stats(now){
  const intervals=[];for(let i=1;i<times.length;i++)intervals.push(times[i]-times[i-1]);
  if(times.length&&Number.isFinite(now)&&now-times[times.length-1]>=minMs)intervals.push(now-times[times.length-1]);
  intervals.sort((a,b)=>a-b);
  const percentile=p=>intervals.length?intervals[Math.max(0,Math.ceil(p*intervals.length)-1)]:null;
  return {targetFPS:120,targetFrameMs:1000/120,renderFPS:read(now),samples:intervals.length,p50Ms:percentile(.5),p95Ms:percentile(.95),maxMs:percentile(1)};
 }
 return {reset,read,complete,stats};
}
const wcRenderedFPS=wcRenderRateMeter();
if(typeof window!=='undefined')window.wcFrameDiagnostics=()=>wcRenderedFPS.stats(performance.now());
if(typeof document!=='undefined')document.addEventListener('visibilitychange',()=>{if(document.hidden){wcRenderedFPS.reset();frames=ft=0;}});
function wcRenderFPSValue(now=performance.now()){return wcRenderedFPS.read(now);}
function wcRenderFPSLabel(now=performance.now()){const r=wcRenderFPSValue(now);return r==null?'–':r<10?r.toFixed(1):String(Math.round(r));}

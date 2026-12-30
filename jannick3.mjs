const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const wrap=v=>{const r=v%360;return r>=180?r-360:r< -180?r+360:r;};
const smooth=(a,b,dt)=>a+(b-a)*(1-Math.exp(-12*dt));
export class JannickState {
 constructor(random=Math.random){this.random=random;this.headYaw=0;this.headPitch=0;this.pupilX=0;this.pupilY=0;this.fatigue=0;this.blink=0;this.clock=0;this.nextBlink=2+random()*3;this.nextGlance=1;this.glanceX=0;this.glanceY=0;this.sauce=[];this.wiping=0;this.idle=0;this.recoveryWiped=false;this.motionSpeed=0;this.weightShift=0;}
 update(dt,{cameraYaw=0,cameraPitch=0,bodyYaw=0,moving=false,sprinting=false,cameraMoving=false,grounded=true}={}){
 // Bound elapsed time; exponential gaze smoothing and clamped gait steps remain stable for the full interval.
 const elapsed=clamp(Number.isFinite(dt)?dt:0,0,1);
 dt=elapsed;this.clock+=elapsed;
 // Animation-only inertia, in normalized gait units; actual world collision remains the controller's responsibility.
 const target=moving?(sprinting?1:.48):0;
 const previous=this.motionSpeed;
 const rate=grounded?(target>previous?2.8:4.2):.7;
 this.motionSpeed=previous+clamp(target-previous,-rate*dt,rate*dt);
 const acceleration=dt>0?(this.motionSpeed-previous)/dt:0;
 this.weightShift=smooth(this.weightShift,grounded?clamp(acceleration/4.2,-1,1):0,dt);
 this.idle=moving||cameraMoving||!grounded?0:this.idle+elapsed;
 if(this.clock>=this.nextGlance){this.glanceX=(this.random()-.5)*12;this.glanceY=(this.random()-.5)*8;this.nextGlance=this.clock+1+this.random()*3;}
 cameraYaw=Number.isFinite(cameraYaw)?cameraYaw:0;bodyYaw=Number.isFinite(bodyYaw)?bodyYaw:0;cameraPitch=Number.isFinite(cameraPitch)?cameraPitch:0;
 const yaw=wrap(wrap(cameraYaw)-wrap(bodyYaw)+(this.idle>1?this.glanceX:0)),pitch=clamp(cameraPitch+(this.idle>1?this.glanceY:0),-80,80);
 const x=clamp(yaw,-20,20),y=clamp(pitch,-15,15);
 this.headYaw=smooth(this.headYaw,clamp(yaw-x,-65,65),dt);
 this.headPitch=smooth(this.headPitch,clamp(pitch-y,-45,45),dt);
 this.pupilX=smooth(this.pupilX,x/20,dt);this.pupilY=smooth(this.pupilY,y/15,dt);
 if(this.clock>=this.nextBlink){this.blinkStart=this.clock-Math.min(Math.max(this.clock-this.nextBlink,.04),.08);this.nextBlink=this.clock+2+this.random()*4;}
 const t=this.clock-(this.blinkStart??-10);
 // Close quickly, hold briefly, reopen smoothly; bounded even at coarse frame intervals.
 const ease=x=>x*x*(3-2*x);
 this.blink=t<0||t>=.24?0:t<.08?ease(t/.08):t<.12?1:1-ease((t-.12)/.12);
 if(sprinting&&moving){this.fatigue=clamp(this.fatigue+elapsed*.22,0,1);this.wiping=0;this.recoveryWiped=false;}else{if(grounded&&!moving&&this.fatigue>.25&&!this.recoveryWiped){this.wiping=1.2;this.recoveryWiped=true;}else{if((moving||!grounded)&&this.wiping>0)this.recoveryWiped=false;this.wiping=moving||!grounded?0:Math.max(0,this.wiping-elapsed);}this.fatigue=clamp(this.fatigue-elapsed*.3,0,1);}
 return this.snapshot();
 }
 spray(kind,angle=0,strength=.5){if(!['ketchup','mayo'].includes(kind))return;if(!Number.isFinite(angle)||!Number.isFinite(strength))return;angle=wrap(angle);strength=clamp(strength,0,1);for(let i=0;i<Math.ceil(strength*24);i++){this.sauce.push({kind,u:((angle/360+(this.random()-.5)*.24)%1+1)%1,v:.15+this.random()*.7,r:.012+this.random()*.045*strength});}this.sauce=this.sauce.slice(-128);}
 wash(){this.sauce=[];}
 snapshot(){return {motionSpeed:this.motionSpeed,weightShift:this.weightShift,headYaw:this.headYaw,headPitch:this.headPitch,pupilX:this.pupilX,pupilY:this.pupilY,blink:this.blink,sweat:this.fatigue,tongue:this.fatigue>.2,wipe:this.wiping,sauce:this.sauce.map(s=>({...s}))};}
}

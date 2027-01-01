const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const source=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const buttons=()=>Array.from({length:16},()=>({pressed:false,value:0}));
function setup(initial=[0,0,0,0]){
 const input={x:0,y:0,gas:false,brake:false,fire:false},touch=new Map(),keys=new Set(),events={},docs={},look=[],actions=[];
 const joy={getBoundingClientRect:()=>({left:0,top:0,width:100,height:100}),hasPointerCapture:()=>false};
 const knob={style:{},getBoundingClientRect:()=>({width:20,height:20})};
 let focus=true,throwPoll=false;
 const pad={index:0,id:'V4 pad',mapping:'standard',connected:true,buttons:buttons(),axes:initial.slice()};
 let pads=[pad];
 const sandbox={
  input,touch,keys,player:{x:0,z:0,walkSpeed:0,gait:0},walkPhase:0,mx:0,my:0,scene:'play',phoneOpen:false,
  car:null,aim:false,weapon:0,wheelOpen:false,wheelUntil:0,jump:0,jv:0,roomAt:null,race:null,clock:0,blocks:[],performance:{now:()=>1000},
  navigator:{getGamepads:()=>{if(throwPoll)throw Error('Gamepad API blocked');return pads}},
  document:{hidden:false,hasFocus:()=>focus,activeElement:null,addEventListener:(type,fn)=>docs[type]=fn},
  window:{addEventListener:(type,fn)=>events[type]=fn},
  clamp:(v,a,b)=>Math.max(a,Math.min(v,b)),active:()=>sandbox.scene==='play'&&!sandbox.phoneOpen,
  $:id=>id==='joy'?joy:id==='knob'?knob:id==='pause'?{click:()=>{actions.push('pause');sandbox.scene='pause';vm.runInContext('resetInput()',ctx)}}:id==='start'?{click:()=>{actions.push('resume');sandbox.scene='play'}}:id==='cc7cam'?{click:()=>actions.push('camera')}:{children:[]},
  showPhone:()=>{actions.push('phone');sandbox.phoneOpen=true;vm.runInContext('resetInput()',ctx)},
  closePhone:()=>{actions.push('close-phone');sandbox.phoneOpen=false;vm.runInContext('resetInput()',ctx)},
  lookMove:(x,y)=>look.push([x,y]),action:()=>actions.push('action'),playerPunch:()=>actions.push('punch'),
  closeWheel:()=>{sandbox.wheelOpen=false},openWheel:()=>{sandbox.wheelOpen=true},clearWalk:()=>true,
 };
 const ctx=vm.createContext(sandbox);
 vm.runInContext(source.reset+'\n'+source.joy+'\n'+source.restore+'\n'+source.pad,ctx);
 const evalJs=s=>vm.runInContext(s,ctx),tick=()=>evalJs('wcPadTick(.016)'),neutral=()=>{pad.axes=[0,0,0,0];pad.buttons=buttons();tick()},
 move=(x=.75,y=0)=>{pad.axes=[x,y,0,0];tick()},button=(i,v=true)=>{pad.buttons[i]={pressed:v,value:Number(v)};tick()},
 state=()=>evalJs('JSON.stringify({armed:wcPad.armed,owned:wcPad.owned,sprint:wcPad.sprint,wall:wcPad.wall,held:wcPad.held,hover:wcPad.hover,id:wcPad.id})');
 return {sandbox,input,touch,keys,events,docs,joy,knob,look,actions,pad,tick,neutral,move,button,state,evalJs,
  focus:v=>focus=v,throwPoll:v=>throwPoll=v,pads:v=>pads=v};
}
const armed=e=>JSON.parse(e.state()).armed;
const noMove=e=>{assert.ok(e.input.x===0);assert.ok(e.input.y===0);};
const e=setup([.8,0,0,0]);
// Initial connection while analog sticks/buttons are held must be inert.
e.pad.buttons[3]={pressed:true,value:1};e.tick();noMove(e);assert.equal(e.actions.length,0);assert.equal(armed(e),false);
e.neutral();assert.equal(armed(e),true);noMove(e);e.move(.8,0);assert.ok(e.input.x>.6);
e.pad.axes=[0,-.8,0,0];e.tick();assert.ok(e.input.y>.6); // current V4 left stick movement preserved
e.pad.axes=[0,0,.8,-.4];e.tick();noMove(e);assert.ok(e.look.at(-1)[0]>0);assert.ok(e.look.at(-1)[1]<0); // right stick camera preserved
// Manual camera-only touch releases stale pad movement and prevents held-stick resume.
e.move();e.touch.set(1,{el:'camera',x:10,y:10});e.tick();noMove(e);assert.equal(armed(e),false);
e.touch.clear();e.tick();noMove(e);e.neutral();e.move();assert.ok(e.input.x>.5);
// Manual joystick input preserves the actual touch vector, not the last controller axes.
e.touch.set(2,{el:e.joy,x:50,y:10});e.evalJs('joy(50,10)');const touchY=e.input.y;e.tick();
assert.equal(e.input.x,0);assert.equal(e.input.y,touchY);assert.ok(touchY>.5);assert.notEqual(e.knob.style.transform,'none');
e.touch.clear();e.evalJs('restoreMovement()');e.tick();noMove(e);e.neutral();e.move();assert.ok(e.input.x>.5);
// Keyboard takes ownership without discarding held valid keys.
e.keys.add('w');e.keys.add('d');e.tick();assert.equal(e.input.x,1);assert.equal(e.input.y,1);assert.equal(e.keys.size,2);
e.keys.clear();e.evalJs('restoreMovement()');e.tick();noMove(e);e.neutral();e.move();assert.ok(e.input.x>.5);
// Explicit reset and visibility/focus transitions require neutral before movement.
e.evalJs('wcPad.held=.5;wcPad.hover=2;resetInput()');assert.equal(JSON.parse(e.state()).held,0);assert.equal(JSON.parse(e.state()).hover,-1);noMove(e);e.tick();noMove(e);
e.neutral();e.move();e.focus(false);e.events.blur();noMove(e);e.tick();noMove(e);e.focus(true);e.tick();noMove(e);e.neutral();e.move();
e.sandbox.document.hidden=true;e.docs.visibilitychange();noMove(e);e.tick();noMove(e);e.sandbox.document.hidden=false;e.tick();noMove(e);e.neutral();e.move();
// Disconnect/reconnect at same index, replacement identity, and API error.
e.events.gamepaddisconnected({gamepad:e.pad});noMove(e);e.tick();noMove(e);e.neutral();e.move();
e.pad.id='replacement';e.tick();noMove(e);e.neutral();e.move();e.throwPoll(true);assert.doesNotThrow(e.tick);noMove(e);
e.throwPoll(false);e.tick();noMove(e);e.neutral();e.move();assert.ok(e.input.x>.5);
// Typing and menu transitions are manual boundaries, not movement sources.
e.sandbox.document.activeElement={closest:()=>true};e.tick();noMove(e);e.sandbox.document.activeElement=null;e.tick();noMove(e);e.neutral();e.move();
e.sandbox.scene='pause';e.tick();noMove(e);e.sandbox.scene='play';e.tick();noMove(e);e.neutral();e.move();
// No repeated action edges while held; existing V4 pause and phone buttons work after neutral.
e.neutral();e.button(3);assert.equal(e.actions.at(-1),'action');const n=e.actions.length;e.tick();assert.equal(e.actions.length,n);e.button(3,false);
e.button(15);assert.equal(e.actions.at(-1),'pause');assert.equal(e.sandbox.scene,'pause');e.tick();assert.equal(e.actions.at(-1),'pause');e.neutral();e.button(15);assert.equal(e.actions.at(-1),'resume');assert.equal(e.sandbox.scene,'play');e.neutral();
e.button(12);assert.equal(e.actions.at(-1),'phone');assert.equal(e.sandbox.phoneOpen,true);e.neutral();e.button(12);assert.equal(e.actions.at(-1),'close-phone');
e.neutral();e.button(0);assert.equal(e.sandbox.jv,4.5);e.button(0,false);e.button(1);assert.equal(e.actions.at(-1),'camera');
const manual=setup();manual.pads([]);manual.touch.set(3,{el:manual.joy,x:50,y:10});manual.evalJs('joy(50,10)');const y=manual.input.y;manual.tick();assert.equal(manual.input.y,y);assert.ok(y>.5);
console.log('Actual V4 lifecycle passed: held reconnect, manual camera/joystick/keyboard, reset, blur, visibility, disconnect, replacement, API failure, text/menu focus, preserved button edges/mappings.');

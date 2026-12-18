'use strict';
// CORE #6/#7: mocked DOM/input checks, not browser/Multiplayer integration.
const {readFileSync}=require('node:fs');
const {resolve}=require('node:path');
const s=readFileSync(resolve(__dirname,'..','server.py'),'utf8');
const passed=(()=>{
const rawStart=s.indexOf('_ccCharJS=r"""')+'_ccCharJS=r"""'.length;
const rawEnd=s.indexOf('"""',rawStart);
if(rawStart<15||rawEnd<rawStart)throw Error('character JS block not found');
new Function(s.slice(rawStart,rawEnd));
const start=s.indexOf(" // CORE #6/#7:"),end=s.indexOf(" const wcDesktopKeys=");
if(start<0||end<=start)throw Error("device input block missing");
const src=s.slice(start,end);
const pre=String.raw`
const dot3D=false,location={pathname:'/'},storage=new Map(saved?[['wurst-city-input-device-v1',saved]]:[]),localStorage={getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)};
let resets=0,unlocks=0,releases=0,aim=true,active=()=>true;
const resetInput=()=>resets++,unlock=()=>unlocks++,wcReleaseMouse=()=>releases++,airHeld=new Set(['throttleplus']),clearBoatInput=()=>{};
const matchMedia=q=>({matches:q.includes('coarse')?coarse:fine});
function node(){return {hidden:false,inert:false,isConnected:true,dataset:{},attrs:{},children:[],setAttribute(k,v){this.attrs[k]=v},append(n){this.children.push(n)},insertBefore(n){this.children.push(n)},focus(){document.activeElement=this},closest(){return null},querySelector(){return null},querySelectorAll(){return []}}}
const mobile=node(),desktop=node(),hint=node();mobile.dataset.mode='mobile';desktop.dataset.mode='desktop';
const menu=node(),hud=node(),quality=node(),items=node(),more=node();more.hidden=true;
const nodes={menu,hud,quality,cc76items:items,cc76menu:more};const $=k=>nodes[k]||null;
const listeners={};const document={head:node(),body:node(),activeElement:node(),createElement(tag){const n=node();if(tag==='section'){n.querySelectorAll=()=>[mobile,desktop];n.querySelector=sel=>sel==='#wcDeviceHint'?hint:sel.includes('mobile')?mobile:desktop;}return n},querySelectorAll(){return [...menu.children,...items.children].filter(n=>n.dataset.wcDeviceSetting)},addEventListener(k,fn){listeners[k]=fn}};
class MutationObserver{constructor(fn){this.fn=fn}observe(){}}
`;
const harness=new Function("saved","coarse","fine",pre+src+`
wcInitDevice();
return {state:()=>({mode:wcDeviceMode,hidden:wcDevicePanel.hidden,body:document.body.dataset.wcDevice,menuInert:menu.inert,hudInert:hud.inert,active:active(),saved:storage.get(wcDeviceStorage),focus:document.activeElement===mobile?'mobile':document.activeElement===desktop?'desktop':'other',resets,unlocks,releases,air:airHeld.size,aim}),apply:wcApplyDevice,open:wcOpenDevice,text:wcTextEntry,contact:(type,pointerType,targetMatch)=>{let prevented=false,stopped=false;wcDesktopContact({type,pointerType,cancelable:true,target:{closest:()=>targetMatch},preventDefault(){prevented=true},stopImmediatePropagation(){stopped=true}});return {prevented,stopped}},focusText:()=>listeners.focusin({target:{isContentEditable:true}})};
`);
let n=0;function check(v,msg){if(!v)throw Error(msg);n++}
const a=harness(null,true,false);let q=a.state();
check(!q.hidden&&q.menuInert&&q.hudInert&&!q.active&&q.focus==="mobile","first launch modal, recommendation and input gate");
a.apply("desktop");q=a.state();
check(q.hidden&&!q.menuInert&&!q.hudInert&&q.active&&q.saved==="desktop"&&q.body==="desktop","desktop selection persistence");
check(a.contact("pointerdown","touch",true).stopped&&a.contact("touchstart",null,true).prevented,"desktop touch blocked");
check(!a.contact("pointerdown","mouse",true).stopped&&!a.contact("touchstart",null,false).stopped,"desktop mouse and menus unaffected");
a.open();check(!a.state().hidden&&!a.state().active,"settings opens modal");
a.apply("mobile");q=a.state();
check(q.body==="mobile"&&q.saved==="mobile"&&!a.contact("touchstart",null,true).stopped,"mobile touch restored");
check(a.text({isContentEditable:true})&&!a.text({closest:()=>null}),"editable detection");
let old=q.resets;a.focusText();check(a.state().resets===old+1&&!a.state().aim&&a.state().air===0,"focus reset");
const b=harness("desktop",true,false);check(b.state().hidden&&b.state().body==="desktop","saved explicit mode beats device suggestion");
const c=harness("invalid",false,true);check(!c.state().hidden&&c.state().focus==="desktop","invalid preference shows desktop recommendation");
check(s.indexOf('wcInitDevice();')<s.indexOf('// Independent native touch contacts'),"desktop gate is registered before native touch handlers");
check(s.includes("if(!active()||(wcDeviceEnabled&&wcDeviceMode==='desktop'))return;"),"native touch guard");
return n;

})();
console.log('CORE device input: '+passed+' mock/static checks passed; character JS syntax parsed');

const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const src=fs.readFileSync(process.argv[2],'utf8'),ast=acorn.parse(src,{ecmaVersion:'latest'});
function find(n){if(!n||typeof n!=='object')return null;if(n.type==='FunctionDeclaration'&&n.id?.name==='paintMap')return n;for(const v of Object.values(n)){if(Array.isArray(v)){for(const x of v){const found=find(x);if(found)return found}}else{const found=find(v);if(found)return found}}return null;}
const fn=find(ast);assert(fn,'actual geographic paintMap missing');
let draws=[],stack=0,gps=0,path=[];
const g={fillRect(){},drawImage(){},fillText(){},save(){stack++},restore(){stack--},beginPath(){path=[]},arc(x,y,r){path.push(['dot',x,y,r])},moveTo(x,y){path.push(['M',x,y])},lineTo(x,y){path.push(['L',x,y])},closePath(){},stroke(){},fill(){draws.push({style:this.fillStyle,path:path.map(v=>[...v])})}};
const c={width:200,height:200,getContext:()=>g};
const s={Math,Number,roomAt:null,car:null,player:{x:0,z:0,a:0},miniWide:false,mapView:{x:0,z:0,zoom:1},range:[-100,100,-100,100],mapFit:()=>.1,mapReset(){},tiles:new Map(),overviewTiles:new Map(),peers:new Map([['peer',{x:3,z:4,name:'p'}]]),geoPlaces:[{door:{x:5,z:6},label:'Shop'}],geoRamps:[],wcNewCity:true,wcGeoNavPaint(){gps++},c};
const ctx=vm.createContext(s);vm.runInContext(src.slice(fn.start,fn.end),ctx);
function check(mini,heading,expected){draws=[];stack=0;s.player.a=heading;vm.runInContext(`paintMap(c,${mini})`,ctx);assert.equal(stack,0);const a=draws.at(-1);assert.equal(a.style,'white');assert.equal(a.path.length,3);assert.equal(a.path[0][0],'M');assert(Math.abs(a.path[0][1]-expected[0])<1e-8);assert(Math.abs(a.path[0][2]-expected[1])<1e-8);assert(draws.some(x=>x.path[0][0]==='dot'&&x.style==='#63eddc'));assert(draws.some(x=>x.path[0][0]==='dot'&&x.style==='#ffce72'));}
check(true,0,[100,108]);check(true,Math.PI/2,[108,100]);check(true,Math.PI,[100,92]);check(true,-Math.PI/2,[92,100]);check(false,Math.PI/2,[110,100]);
s.car={x:2,z:5,a:Math.PI};check(true,Math.PI/2,[100,92]);s.car=null;s.roomAt={door:{x:1,z:2}};check(true,Math.PI/2,[108,100]);s.roomAt=null;const before=gps;s.wcNewCity=false;check(true,0,[100,108]);assert.equal(gps,before);assert(gps>=7);console.log('Actual emitted geographic player arrow: eight directional, actor/room, peer/POI and GPS cases PASS.');

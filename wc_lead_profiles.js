/* Fictional Wurst City main-character roles. Currency is local game cash,
   not the account's server-side Coast Dollar balance. */
const WCLeadProfiles=(()=>{
 const roles={3:{name:'Michael',cash:1000000,weapon:1,expression:1},0:{name:'Niko',cash:10000,weapon:3,expression:0},1:{name:'Claude',cash:0,weapon:0,expression:-1}};
 const valid=id=>[0,1,3].includes(Number(id)),key=id=>valid(id)?Number(id):3;
 const number=(v,f=0)=>Number.isFinite(v)?Math.max(-1e12,Math.min(1e12,Math.round(v))):f;
 const safe=(id,v)=>({cash:number(v?.cash,roles[id].cash),bank:Math.max(0,number(v?.bank)),weapon:Math.max(0,Math.min(5,number(v?.weapon,roles[id].weapon)))});
 function create(){
  let wallets={},active=null;
  const seed=id=>safe(id);
  function reset(){wallets={};active=null;}
  function activate(id){id=key(id);if(!wallets[id])wallets[id]=seed(id);active=id;return {...wallets[id]};}
  function capture(v){if(active!==null)wallets[active]=safe(active,v);}
  function snapshot(){return {version:1,active, wallets:Object.fromEntries(Object.entries(wallets).map(([k,v])=>[k,{...v}]))};}
  function restore(saved,legacy,id){
   reset();
   if(saved?.version===1&&saved.wallets&&typeof saved.wallets==='object'){
    for(const n of [0,1,3])if(saved.wallets[n]&&typeof saved.wallets[n]==='object')wallets[n]=safe(n,saved.wallets[n]);
   }else if(legacy){
    // Migration preserves the old default lead's existing balance, never grants it repeatedly.
    wallets[3]=safe(3,{cash:Math.max(roles[3].cash,number(legacy.cash)),bank:legacy.bank,weapon:roles[3].weapon});
   }
   return activate(id);
  }
  return {reset,activate,capture,snapshot,restore,get active(){return active;}};
 }
 return {roles,valid,create};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=WCLeadProfiles;

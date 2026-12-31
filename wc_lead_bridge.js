const wcLeadWallets=WCLeadProfiles.create();
function wcLeadRead(){return {cash,bank:extra?.bank||0,weapon};}
function wcLeadApply(v){cash=v.cash;if(extra)extra.bank=v.bank;weapon=ccLoadoutOn()?v.weapon:0;aim=false;input.fire=false;try{hud();}catch(_){}}
window.wcLeadBegin=function(reset=true){if(reset)wcLeadWallets.reset();wcLeadApply(wcLeadWallets.activate(selection));};
window.wcLeadEnterWorld=function(){if(wcLeadWallets.active!==null)wcLeadWallets.capture(wcLeadRead());wcLeadApply(wcLeadWallets.activate(selection));};
window.wcLeadSnapshot=function(){if(wcLeadWallets.active===null)wcLeadWallets.activate(selection);wcLeadWallets.capture(wcLeadRead());return wcLeadWallets.snapshot();};
window.wcLeadRestore=function(d){wcLeadApply(wcLeadWallets.restore(d?.leadProfiles,{cash:d?.cash,bank:d?.extra?.bank},selection));};
function wcLeadSwitch(value){if(releaseStarted&&['play','pause'].includes(scene)&&wcLeadWallets.active!==null&&wcLeadWallets.active!==value){wcLeadWallets.capture(wcLeadRead());wcLeadApply(wcLeadWallets.activate(value));queueMicrotask(()=>{if(releaseSafe()&&!releaseBusy)releaseSave(false).catch(()=>{});});}}

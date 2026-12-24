// Approved V12 road policy: retain original V10 geometry without repair.
export const roadPolicy = Object.freeze({source:"V10",repair:false,discardedRevisions:["V12.6","V12.7"]});
export function selectRoadNetwork(originalV10Roads){
 if(!Array.isArray(originalV10Roads)||originalV10Roads.length===0)throw new TypeError("Original V10 road data required");
 return originalV10Roads;
}
// Runtime loader and original V10 data import are still pending.

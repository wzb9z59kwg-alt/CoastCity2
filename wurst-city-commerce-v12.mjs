// Commerce metadata loader; no changes to building geometry.
export async function loadCommerce(url){const r=await fetch(url);if(!r.ok)throw Error("Commerce data unavailable");const d=await r.json();if(!Array.isArray(d.shops)||!d.resort)throw Error("Invalid commerce data");return d;}
export function isOpen(shop,hour){return hour>=shop.hours[0]&&hour<shop.hours[1];}
export function commerceByBuilding(data){return new Map([...data.shops,data.resort].map(x=>[x.building_id,x]));}
// Storefront models, hotel amenities and interiors are pending.

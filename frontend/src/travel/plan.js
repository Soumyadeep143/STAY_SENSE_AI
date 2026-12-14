const dayMs=86400000;
export function cents(value) {
  const match=/^(\d{1,6})(?:\.(\d{1,2}))?$/.exec(String(value));
  return match ? Number(match[1])*100+Number((match[2]||'').padEnd(2,'0')) : null;
}
function dateMillis(value) {
  if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return NaN;
  const time=Date.parse(value+'T00:00:00Z');
  return Number.isFinite(time)&&new Date(time).toISOString().slice(0,10)===value ? time : NaN;
}
export const km=(a,b)=>Math.hypot((a[0]-b[0])*111,(a[1]-b[1])*111*Math.cos(a[0]*Math.PI/180));
export function makePlan(cities,input,overrides={}) {
  const city=Object.hasOwn(cities,input.city)?cities[input.city]:null, start=dateMillis(input.start), end=dateMillis(input.end), nights=(end-start)/dayMs;
  const budget=cents(input.budget), custom=input.nightly==='' ? null : cents(input.nightly), party=Number(input.party);
  if(!city||!Number.isInteger(nights)||nights<1||nights>14||!Number.isInteger(party)||party<1||party>12||!budget||(input.nightly!==''&&custom===null))throw Error('Choose a supported city, enter 1–14 nights, 1–12 travelers and a valid USD budget.');
  const rooms=Math.ceil(party/2);
  const perRoomNight=custom ?? Math.floor(budget*.55/(rooms*nights));
  const lodging=perRoomNight*rooms*nights;
  if(lodging>budget)return {shortfall:lodging-budget,lodging,rooms,nights};
  const other=budget-lodging, food=Math.floor(other*.55), transport=Math.floor(other*.20), admission=Math.floor(other*.15), reserve=other-food-transport-admission;
  const hotels=city.suggestions.filter(p=>p.kind==='hotel'), stay=hotels.find(p=>p.id===input.hotel)||hotels[0];
  if(!stay)throw Error('This city does not have a verified place record for lodging.');
  const pick=kind=>city.suggestions.filter(p=>p.kind===kind).sort((a,b)=>km(stay.coords,a.coords)-km(stay.coords,b.coords));
  const attractions=pick('attraction'), dining=pick('food'), transit=pick('transport');
  const days=Array.from({length:nights+1},(_,i)=>{
    const valid=city.suggestions.filter(p=>p.kind!=='hotel');
    const normal=i===0?[transit[0],attractions[0],dining[0]]:i===nights?[transit[0]]:[attractions[i],dining[i%dining.length]];
    const list=Array.isArray(overrides[i])?overrides[i].map(id=>valid.find(p=>p.id===id)).filter(Boolean):normal.filter(Boolean);
    return {date:new Date(start+i*dayMs).toISOString().slice(0,10), stops:list, overnight:i<nights};
  });
  return {city,stay,rooms,nights,days,budget,perRoomNight,lodging,food,transport,admission,reserve,isTarget:custom===null};
}
export function snapshot(input,edits) {return {v:1,input:{city:input.city,start:input.start,end:input.end,party:input.party,budget:input.budget,nightly:input.nightly,hotel:input.hotel},edits};}
export function readSnapshot(encoded) {
  if(!encoded||encoded.length>8000)return null;
  try {
    const obj=JSON.parse(decodeURIComponent(encoded));
    if(obj?.v!==1||!obj.input||!obj.edits||Array.isArray(obj.edits))return null;
    const keys=['city','start','end','party','budget','nightly','hotel'];
    if(keys.some(x=>typeof obj.input[x]!=='string'||obj.input[x].length>50))return null;
    if(Object.entries(obj.edits).some(([key,list])=>!/^\d{1,2}$/.test(key)||!Array.isArray(list)||list.length>8||list.some(x=>typeof x!=='string'||!/^Q\d+$/.test(x))))return null;
    return snapshot(obj.input,obj.edits);
  } catch{return null;}
}

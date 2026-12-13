let snapshot;
async function read(path,signal) {
  const response=await fetch(`/catalog/${path}.json`, {signal});
  if(!response.ok)throw new Error('The bundled catalog could not be loaded.');
  return response.json();
}
export async function snapshotCities(signal){return {status:'success',cities:await read('cities',signal)};}
async function rows(signal){if(!snapshot)snapshot=await read('stays',signal);return snapshot;}
const matches=(r,d)=>r.city.toLowerCase()===d.city.toLowerCase()&&(!d.country||r.country.toLowerCase()===d.country.toLowerCase());
export async function snapshotAreas(country,city,signal){return {status:'success',areas:[...new Set((await rows(signal)).filter(r=>matches(r,{country,city})).map(r=>r.area).filter(Boolean))].sort()};}
export async function snapshotSearch(destination,data,signal){
  const list=(await rows(signal)).filter(r=>matches(r,destination)&&(!data.area||r.area===data.area)&&(data.minPrice===''||Number(r.price_usd)>=Number(data.minPrice))&&(data.maxPrice===''||Number(r.price_usd)<=Number(data.maxPrice))&&(data.rating===''||Number(r.rating)>=Number(data.rating))&&(!data.roomType||r.room_type===data.roomType)&&(!data.english||/^(yes|excellent)$/i.test(r.english_friendly))&&(!data.family||/^yes$/i.test(r.family_friendly)));
  return {status:list.length?'success':'no_results',total_results:list.length,hotels:list.slice(0,20).map(stay=>({...stay,data_kind:'sample',availability:'not_checked',bookable:false})),source:await read('source',signal)};
}

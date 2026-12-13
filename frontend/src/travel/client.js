const standalone = import.meta.env.VITE_CATALOG_SNAPSHOT === 'true';
const apiOrigin = (import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')).replace(/\/$/, '');
export const catalogConfigured = !standalone;
const snapshot = () => import('./snapshot');
const strings = list => Array.isArray(list) && list.every(value=>typeof value==='string');
const hotels = list => Array.isArray(list) && list.every(item=>item && typeof item.hotel_name==='string' && typeof item.city==='string');
const parse = (result,validate) => {
  if(!result || !validate(result)) throw new Error('The catalog returned an unexpected response. Try again.');
  return result;
};

/** @param {string} path @param {{body?:object,signal?:AbortSignal}} [options] */
async function request(path, {body, signal} = {}) {
  if (standalone) throw new Error('The public catalog endpoint has not been configured.');
  const timeout = AbortSignal.timeout(30_000);
  try {
    const response = await fetch(`${apiOrigin}/api/v1/travel${path}`, {
      method: body ? 'POST' : 'GET',
      headers: body ? {'Content-Type':'application/json'} : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
    });
    if (!response.ok) throw new Error(`Catalog request failed (${response.status}).`);
    const result = await response.json();
    if (result.status === 'error') throw new Error('The catalog could not complete the request.');
    return result;
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error(error.name === 'TimeoutError' ? 'The catalog is taking longer than usual. Try again.' : 'The catalog could not be reached. Try searching again.');
  }
}
export async function getCities(signal) { return parse(await (!standalone ? request('/locations/cities', {signal}) : (await snapshot()).snapshotCities(signal)), value=>strings(value.cities)); }
export async function getAreas(country, city, signal) { return parse(await (!standalone ? request(`/locations/areas?${new URLSearchParams({country,city})}`, {signal}) : (await snapshot()).snapshotAreas(country,city,signal)),value=>strings(value.areas)); }
export async function searchCatalog(destination, data, signal) {
  if (standalone) return (await snapshot()).snapshotSearch(destination,data,signal);
  const result = await request('/search/advanced', {signal, body:{
    city:destination.city, country:destination.country || null, area:data.area || null,
    min_price:data.minPrice === '' ? null : Number(data.minPrice),
    max_price:data.maxPrice === '' ? null : Number(data.maxPrice),
    min_rating:data.rating === '' ? null : Number(data.rating),
    room_type:data.roomType || null, english_friendly:data.english, family_friendly:data.family,
  }});
  return parse(result,value=>['success','no_results'].includes(value.status) && Number.isInteger(value.total_results) && value.total_results>=0 && hotels(value.hotels));
}

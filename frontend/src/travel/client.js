const standalone = import.meta.env.VITE_CATALOG_SNAPSHOT === 'true';
const apiOrigin = (import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')).replace(/\/$/, '');
export const catalogConfigured = !standalone;
const snapshot = () => import('./snapshot');
const strings = list => Array.isArray(list) && list.every(value=>typeof value==='string');
const hotels = list => Array.isArray(list) && list.every(item=>item && typeof item.hotel_name==='string' && typeof item.city==='string' && item.data_kind==='sample' && item.availability==='not_checked' && item.bookable===false);
const source = value => value?.kind==='sample' && value.availability==='not_checked' && value.bookable===false && typeof value.dataset_updated_at==='string' && Number.isFinite(Date.parse(value.dataset_updated_at)) && /^https:\/\/github\.com\/Soumyadeep143\/STAY_SENSE_AI\/blob\/[a-f0-9]{40}\/backend\/data\/raw\/hotels\.csv$/.test(value.source_url);

const cooldown = new Map();

/**
 * A 30-second timeout that also works where AbortSignal.timeout or
 * AbortSignal.any is missing. Older Safari lacks both, and without this the
 * fetch throws before it is sent, which reads to a visitor as a dead page.
 * @param {AbortSignal} [signal]
 * @param {number} [ms]
 */
function guard(signal, ms = 30_000) {
  if (typeof AbortSignal !== 'undefined'
      && typeof AbortSignal.timeout === 'function'
      && typeof AbortSignal.any === 'function') {
    const timeout = AbortSignal.timeout(ms);
    return { signal: signal ? AbortSignal.any([signal, timeout]) : timeout, done: () => {} };
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(new DOMException('The request took too long.', 'TimeoutError')), ms);
  const relay = () => controller.abort(signal.reason);
  if (signal) {
    if (signal.aborted) relay();
    else signal.addEventListener('abort', relay, { once: true });
  }
  return {
    signal: controller.signal,
    done: () => {
      clearTimeout(timer);
      if (signal) signal.removeEventListener('abort', relay);
    },
  };
}

export class CatalogRateLimit extends Error {
  constructor(retryAfter, now=Date.now()) {
    super('The catalog is limiting requests. Wait before trying again.');
    const delta = /^\d+$/.test(retryAfter || '') ? Number(retryAfter)*1000 : Date.parse(retryAfter || '')-now;
    this.retryAt = now+(Number.isFinite(delta)?Math.max(1000,delta):30_000);
  }
}
const parse = (result,validate) => {
  if(!result || !validate(result)) throw new Error('The catalog returned an unexpected response. Try again.');
  return result;
};

/** @param {string} path @param {{body?:object,signal?:AbortSignal}} [options] */
async function request(path, {body, signal} = {}) {
  if (standalone) throw new Error('The public catalog endpoint has not been configured.');
  const key=path.split('?')[0];
  const blocked=cooldown.get(key);
  if(blocked?.retryAt>Date.now()) throw blocked;
  cooldown.delete(key);
  const gate = guard(signal);
  try {
    const response = await fetch(`${apiOrigin}/api/v1/travel${path}`, {
      method: body ? 'POST' : 'GET',
      headers: body ? {'Content-Type':'application/json'} : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: gate.signal,
    });
    if (response.status===429) {
      const limit=new CatalogRateLimit(response.headers.get('Retry-After'));
      cooldown.set(key,limit);
      throw limit;
    }
    if (!response.ok) {
      // The planner answers 422 with a reason a traveller can act on; the catalog
      // routes answer with a generic message, so fall back to the status code.
      let reason = '';
      try { const body = await response.json(); reason = typeof body?.message === 'string' ? body.message : ''; } catch { /* Non-JSON error body. */ }
      throw new Error(reason || `Catalog request failed (${response.status}).`);
    }
    const result = await response.json();
    if (result.status === 'error') throw new Error('The catalog could not complete the request.');
    return result;
  } catch (error) {
    if (error instanceof CatalogRateLimit || error.name === 'AbortError') throw error;
    throw new Error(error.name === 'TimeoutError' ? 'The catalog is taking longer than usual. Try again.' : 'The catalog could not be reached. Try searching again.');
  } finally {
    gate.done();
  }
}
export async function getCities(signal) { return parse(await (!standalone ? request('/locations/cities', {signal}) : (await snapshot()).snapshotCities(signal)), value=>strings(value.cities)); }
export async function getAreas(country, city, signal) { return parse(await (!standalone ? request(`/locations/areas?${new URLSearchParams({country,city})}`, {signal}) : (await snapshot()).snapshotAreas(country,city,signal)),value=>strings(value.areas)); }
export async function searchCatalog(destination, data, signal) {
  const result = standalone ? await (await snapshot()).snapshotSearch(destination,data,signal) : await request('/search/advanced', {signal, body:{
    city:destination.city, country:destination.country || null, area:data.area || null,
    min_price:data.minPrice === '' ? null : Number(data.minPrice),
    max_price:data.maxPrice === '' ? null : Number(data.maxPrice),
    min_rating:data.rating === '' ? null : Number(data.rating),
    room_type:data.roomType || null, english_friendly:data.english, family_friendly:data.family,
  }});
  return parse(result,value=>['success','no_results'].includes(value.status) && Number.isInteger(value.total_results) && value.total_results>=0 && hotels(value.hotels) && source(value.source));
}

/**
 * Destinations the budget engine can price, with whatever each one is missing.
 * @param {AbortSignal} [signal]
 */
export async function planDestinations(signal) {
  const result = await request('/plan/destinations', {signal});
  return parse(result, value=>value?.status==='success' && Array.isArray(value.destinations));
}

/**
 * Ask the deterministic budget engine for one trip. The engine does the
 * arithmetic; this module never adds up a cost itself.
 * @param {{origin:string,destination:string|null,budget:{amount:number,scope:string},travellers:number,days:number}} payload
 * @param {AbortSignal} [signal]
 */
export async function planBudget(payload, signal) {
  const result = await request('/plan/budget', {signal, body: payload});
  if (!result || !['ok','incomplete_data'].includes(result.status)) throw new Error('The budget engine returned an unexpected response.');
  return result;
}

/** Read a trip written in plain words. The engine prices it; this only parses. */
export async function askTrip(text, signal) {
  const result = await request('/plan/ask', {signal, body: {text}});
  if (!result || !['success','needs_more','unknown_destination','unknown_origin','cannot_price'].includes(result.status)) throw new Error('The reader returned an unexpected response.');
  return result;
}

/** The world catalogue: every row carries the evidence tier behind it. */
/** Cities the collector read but could not complete, with what is missing and why. */
export async function partialDestinations(signal) {
  const result = await request('/plan/partials', { signal });
  if (!result || result.status !== 'success') throw new Error('The partial records did not answer.');
  return result.partials;
}

/** Read one cited page again. Read-only: the server writes nothing. */
export async function recheckSource(url, signal) {
  return request(`/plan/recheck?${new URLSearchParams({ url })}`, { signal });
}

export async function searchCities(query, signal) {
  const result = await request(`/plan/cities?${new URLSearchParams({q: query, limit: '8'})}`, {signal});
  if (!result || result.status !== 'success') throw new Error('The destination catalogue did not answer.');
  return result;
}

/** A country-level estimate for a city with no cost record of its own. */
export async function estimateCountry(city, travellers, days, signal) {
  const query = new URLSearchParams({city, travellers: String(travellers), days: String(days)});
  const result = await request(`/plan/estimate?${query}`, {signal});
  if (!result || !result.status) throw new Error('The estimate did not answer.');
  return result;
}

/** Home destination cards, each carrying the evidence tier behind it. */
export async function featuredDestinations(signal) {
  const result = await request('/plan/featured', {signal});
  if (!result || result.status !== 'success') throw new Error('The destination cards did not answer.');
  return result;
}

/* ---- Accounts and saved trips -------------------------------------------
   The session lives in an HttpOnly cookie the API sets, so every call here
   carries credentials and the page never touches the token. */

async function account(path, {body, method} = {}) {
  const response = await fetch(`${apiOrigin}/api/v1/accounts${path}`, {
    method: method || (body ? 'POST' : 'GET'),
    headers: body ? {'Content-Type':'application/json'} : undefined,
    body: body ? JSON.stringify(body) : undefined,
    credentials: 'include',
  });
  let payload = {};
  try { payload = await response.json(); } catch { /* an empty body is a failure we report below */ }
  return { ok: response.ok, status: response.status, ...payload };
}

export const accountMe = () => account('/me');
export const accountRegister = (email, password) => account('/register', {body:{email, password}});
export const accountLogin = (email, password) => account('/login', {body:{email, password}});
export const accountLogout = () => account('/logout', {body:{}});
export const savedTrips = () => account('/trips');
export const saveTrip = (title, payload) => account('/trips', {body:{title, payload}});
export const deleteTrip = (id) => account(`/trips/${encodeURIComponent(id)}`, {method:'DELETE'});

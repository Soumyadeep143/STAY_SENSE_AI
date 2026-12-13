import {lazy,Suspense,useEffect,useState} from 'react';
import {defaultFilters,featured,mapLink,price,stayKey} from './places';
import {catalogConfigured,CatalogRateLimit,getAreas,searchCatalog} from './client';
import {Icon} from './icons';
import {Retry} from './Retry';
const DestinationMap=lazy(()=>import('./DestinationMap'));


function Provenance({source}) {
  if(!source)return null;
  const date=new Intl.DateTimeFormat('en-US',{timeZone:'UTC',dateStyle:'long'}).format(new Date(source.dataset_updated_at));
  return <p className="provenance"><a href={source.source_url}>StaySense sample CSV</a> · Dataset last updated <time dateTime={source.dataset_updated_at}>{date} (UTC)</time>. This is the source file’s revision date, not a price or availability check.</p>;
}


function Filters({onApply,filters,destination}) {
  const [draft,setDraft] = useState(filters);
  useEffect(()=>setDraft(filters),[filters]);
  const [areas,setAreas] = useState([]);
  const [areasState,setAreasState] = useState('loading');
  const [areasRetry,setAreasRetry] = useState(0);
  const [areasLimit,setAreasLimit] = useState(0);
  const [error,setError] = useState('');
  useEffect(()=>{
    const ctrl = new AbortController();
    setAreasState('loading');
    getAreas(destination.country,destination.city,ctrl.signal).then(r=>{setAreas(r.areas);setAreasState('ready');}).catch(e=>{if(e.name!=='AbortError'){setAreasLimit(e instanceof CatalogRateLimit?e.retryAt:0);setAreasState('error');}});
    return ()=>ctrl.abort();
  },[destination,areasRetry]);
  const field=(key,event)=>{setDraft(prev=>({...prev,[key]:event.target.type==='checkbox' ? event.target.checked : event.target.value}));setError('');};
  function submit(event) {
    event.preventDefault();
    if (draft.minPrice!=='' && draft.maxPrice!=='' && Number(draft.minPrice)>Number(draft.maxPrice)) {setError('Maximum price must be at least the minimum.');return;}
    onApply(draft);
  }
  return <details className="filter-panel" open={matchMedia("(min-width: 660px)").matches ? true : undefined}>
    <summary><Icon name="sliders" size={18}/> Search filters</summary>
    <form onSubmit={submit} className="filters">
      <label>Neighborhood<select disabled={areasState!=='ready'} value={draft.area || ''} onChange={e=>field('area',e)}><option value="">All neighborhoods</option>{areas.map(a=><option key={a}>{a}</option>)}</select></label>
      {areasState==='loading'&&<p className="help-copy" role="status">Loading neighborhoods…</p>}
      {areasState==='error'&&<p className="help-copy" role="status">{areasLimit?'Neighborhood lookups are rate-limited.':'Neighborhoods are unavailable.'} <Retry at={areasLimit} onRetry={()=>setAreasRetry(n=>n+1)} label="Retry neighborhoods"/></p>}
      <div className="price-fields"><label>Min. USD<input type="number" min={0} step={1} value={draft.minPrice} onChange={e=>field('minPrice',e)}/></label><label>Max. USD<input type="number" min={0} step={1} value={draft.maxPrice} onChange={e=>field('maxPrice',e)}/></label></div>
      <label>Minimum sample rating<select value={draft.rating} onChange={e=>field('rating',e)}><option value="">Any rating</option><option value="7">7 / 10</option><option value="8">8 / 10</option><option value="9">9 / 10</option></select></label>
      <label>Stay type<select value={draft.roomType} onChange={e=>field('roomType',e)}><option value="">All types</option><option value="budget">Budget</option><option value="mid-range">Mid-range</option><option value="luxury">Luxury</option><option value="ultra-luxury">Ultra-luxury</option></select></label>
      <label className="tick"><input type="checkbox" checked={draft.english} onChange={e=>field('english',e)}/> English-friendly flag</label>
      <label className="tick"><input type="checkbox" checked={draft.family} onChange={e=>field('family',e)}/> Family-friendly flag</label>
      {error && <p className="field-error" role="alert">{error}</p>}
      <button className="button primary" type="submit">Apply filters</button>
      <button className="button subtle" type="button" onClick={()=>{setDraft(defaultFilters);setError('');onApply(defaultFilters);}}>Reset filters</button>
    </form>
  </details>;
}
function Stay({stay,onSave,isSaved,onCompare,compared,canCompare}) {
  return <article className="stay-card">
    <div className="stay-icon"><Icon name="hotel" size={22}/></div>
    <div className="stay-data"><p className="eyebrow">{stay.area || stay.city}</p><h3>{stay.hotel_name}</h3><span className="sample-label">Sample stay · Not bookable here</span><p>{stay.room_type || 'Type not listed'}{stay.amenities && ` · ${[...new Set(stay.amenities.split(/\s+/))].slice(0,4).join(', ')}`}</p><details className="stay-details"><summary>Catalog details</summary><dl><dt>Catalog rating</dt><dd>{stay.rating ? `${stay.rating} / 10` : 'Not listed'}</dd><dt>English-friendly flag</dt><dd>{stay.english_friendly || 'Not listed'}</dd><dt>Family-friendly flag</dt><dd>{stay.family_friendly || 'Not listed'}</dd></dl><a href={mapLink({city:stay.city,country:stay.country,area:stay.area})}>Look up neighborhood on OpenStreetMap <Icon name="diagonal" size={14}/></a></details></div>
    <div className="stay-actions"><div className="price"><b>{price(stay.price_usd)}</b><small>example / night</small></div><button className="button subtle save-button" type="button" onClick={()=>onSave(stay)} aria-label={isSaved?`${stay.hotel_name} saved`:`Save ${stay.hotel_name}`} disabled={isSaved}><Icon name={isSaved?'check':'add'} size={17}/>{isSaved?'Saved':'Save'}</button><label className="tick compare-toggle"><input type="checkbox" checked={compared} disabled={!compared&&!canCompare} onChange={()=>onCompare(stay)} aria-label={`Compare ${stay.hotel_name}`}/> Compare</label></div>
  </article>;
}
function Comparison({rows}) {
  return <section className="comparison" aria-labelledby="compare-heading"><h3 id="compare-heading">Compare selected stays</h3><p>Sample catalog fields only. None of these stays can be booked here. Pick up to three stays.</p><div className="comparison-grid">{rows.map(r=><article key={stayKey(r)}><h4>{r.hotel_name}</h4><dl><dt>Area</dt><dd>{r.area || r.city}</dd><dt>Example nightly price</dt><dd>{price(r.price_usd)}</dd><dt>Catalog rating</dt><dd>{r.rating ? `${r.rating} / 10` : 'Not listed'}</dd><dt>Type</dt><dd>{r.room_type || 'Not listed'}</dd></dl></article>)}</div></section>;
}
export default function Workspace({destination,onSave,saved}) {
  const [filters,setFilters]=useState(defaultFilters);
  const [result,setResult]=useState(/** @type {{status:string,hotels?:any[],total?:number,message?:string,source?:any,retryAt?:number}} */ ({status:'loading'}));
  const [attempt,setAttempt]=useState(0);
  const [compared,setCompared]=useState([]);
  const [map,setMap]=useState(false);
  useEffect(()=>{
    const request = new AbortController();
    setResult({status:'loading'});
    setCompared([]);
    searchCatalog(destination,filters,request.signal).then(r=>{if(r.status!=='success'&&r.status!=='no_results')throw new Error('The catalog returned an unexpected response.');setResult({status:'done',hotels:r.hotels ?? [],total:r.total_results ?? 0,source:r.source});}).catch(e=>{if(e.name!=='AbortError')setResult({status:'error',message:e.message,retryAt:e instanceof CatalogRateLimit?e.retryAt:0});});
    return ()=>request.abort();
  },[destination,filters,attempt]);
  const place=featured.find(p=>p.city===destination.city);
  return <section className="workspace layout" aria-labelledby="workspace-heading">
    <header className="workspace-top"><p className="eyebrow"><i/> DESTINATION WORKSPACE</p><h1 id="workspace-heading" tabIndex={-1}>{destination.city}</h1><p>Compare example stays, check the neighborhood, and save options to your trip.</p></header>
    <div className="workspace-grid">
      <aside className="workspace-sidebar"><Filters destination={destination} filters={filters} onApply={next=>{setFilters(next);setAttempt(n=>n+1);}}/>
      <section className="map-card" aria-labelledby="map-title"><h2 id="map-title"><Icon name="map" size={20}/> Map & location</h2><p>{place?'Explore the city on an interactive map. The pin shows its center, not a hotel.':'This destination has no curated city pin. Look it up on OpenStreetMap.'}</p>
        {place && <button className="button subtle" aria-expanded={map} onClick={()=>setMap(v=>!v)}>{map?'Hide map':'Show interactive map'}</button>}
        {place && map && <Suspense fallback={<p role="status">Loading map…</p>}><DestinationMap place={place}/></Suspense>}
        <a className="external-link" href={mapLink(destination)} target="_blank" rel="noreferrer">Open city map <Icon name="diagonal" size={16}/><span className="sr-only"> (opens in a new tab)</span></a>
      </section></aside>
      <div className="result-list" aria-busy={result.status==='loading'}>
        <div className="results-header"><div><p className="eyebrow"><i/> CATALOG MATCHES</p><h2>{result.status==='done' ? `${result.total} ${result.total===1?'stay':'stays'} found`:'Explore stays'}</h2></div><span className="dataset-tag">Sample catalog</span></div>
        <p className="dataset-disclaimer">Availability is not checked. These sample stays cannot be booked here. Prices and ratings are examples, not quotes.</p>
        <Provenance source={result.source}/>
        {result.status==='loading' && <div role="status" className="empty-box"><p>Searching the catalog…</p><div className="skeleton"/><div className="skeleton"/></div>}
        {result.status==='error' && <div role="alert" className="empty-box"><h3>Stays couldn’t load</h3><p>{result.message}</p><Retry primary at={result.retryAt} onRetry={()=>setAttempt(n=>n+1)} label="Retry search"/></div>}
        {result.status==='done' && !result.hotels.length && <div className="empty-box" role="status"><h3>No stays match your filters</h3><p>Expand your price range or remove a filter.</p><button className="button primary" onClick={()=>{setFilters(defaultFilters);setAttempt(n=>n+1);}}>Clear filters</button></div>}
        {result.hotels?.length>0 && <div aria-live="polite"><p className="results-count">Showing {result.hotels.length} of {result.total} in catalog order. {catalogConfigured ? "Source: StaySense sample catalog API." : "Source: bundled sample catalog; live inventory not offered."}</p>{result.hotels.map(stay=><Stay key={stayKey(stay)} stay={stay} onSave={onSave} isSaved={saved.some(r=>stayKey(r)===stayKey(stay))} compared={compared.some(r=>stayKey(r)===stayKey(stay))} onCompare={next=>setCompared(items=>items.some(r=>stayKey(r)===stayKey(next))?items.filter(r=>stayKey(r)!==stayKey(next)):[...items,next])} canCompare={compared.length<3}/>)}{compared.length>0&&<Comparison rows={compared}/>}</div>}
      </div>
    </div>
  </section>;
}

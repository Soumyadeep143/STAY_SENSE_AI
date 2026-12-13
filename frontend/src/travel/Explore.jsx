import {useEffect,useRef,useState} from 'react';
import {featured} from './places';
import {CatalogRateLimit,getCities} from './client';
import {Icon} from './icons';
import {Retry} from './Retry';

function Photo({place,hero=false}) {
  const [failed,setFailed] = useState(false);
  if (failed) return <div className="photo-fallback" role="img" aria-label={`${place.city} photo unavailable`}><Icon name="pin" size={32}/><span>{place.city}</span></div>;
  return <img src={`/photos/${place.photo}-560.webp`} srcSet={`/photos/${place.photo}-560.webp 560w, /photos/${place.photo}-960.webp 960w${hero ? ', /photos/bangkok-1280.webp 1280w' : ''}`} sizes={hero ? '(min-width: 1280px) 680px, (min-width: 850px) 52vw, 94vw' : '(min-width: 1080px) 390px, (min-width: 660px) 31vw, 92vw'} alt={place.alt} width="560" height="375" fetchPriority={hero ? 'high' : undefined} loading={hero ? 'eager' : 'lazy'} decoding={hero ? undefined : 'async'} onError={()=>setFailed(true)}/>;
}

export default function Explore({onSearch,onHistory}) {
  const [city,setCity] = useState('');
  const [cities,setCities] = useState(null);
  const [status,setStatus] = useState('idle');
  const [error,setError] = useState('');
  const [retry,setRetry] = useState(0);
  const [limit,setLimit] = useState(0);
  const input = useRef(/** @type {HTMLInputElement|null} */ (null));
  useEffect(()=>{
    const ctrl = new AbortController();
    setStatus('pending');
    getCities(ctrl.signal).then(payload=>{if(Array.isArray(payload.cities)){setCities(payload.cities);setStatus('ready');} else setStatus('failed');}).catch(e=>{if(e.name!=='AbortError'){setLimit(e instanceof CatalogRateLimit?e.retryAt:0);setStatus('failed');}});
    return ()=>ctrl.abort();
  },[retry]);
  const options = cities || featured.map(p=>p.city);
  const submit = (event) => {
    event.preventDefault();
    const match = options.find(x=>x.toLowerCase()===city.trim().toLowerCase());
    if (!match) {setError(city.trim() ? 'Choose a city from the destination list.' : 'Enter a destination to search.'); input.current?.focus(); return;}
    onSearch(featured.find(p=>p.city===match) || {city:match,country:''});
  };
  return <>
    <section className="hero layout" aria-labelledby="hero-title">
      <div className="hero-content">
        <p className="eyebrow"><i/> THE TRAVEL INTELLIGENCE WORKSPACE</p>
        <h1 id="hero-title" tabIndex={-1}>Find your<br className="hero-break"/> <em>kind of stay.</em></h1>
        <p className="hero-copy">Build a budget-first itinerary around sourced places in Paris or New York. The separate example catalog remains available for browsing.</p>
        <a className="button primary planner-cta" href="#plan"><Icon name="map" size={19}/> Plan with real places</a><form className="search-box" onSubmit={submit} noValidate>
          <div className="search-field"><Icon name="pin" size={23}/><div><label htmlFor="city-input">DESTINATION</label><input type="text" list="catalog-cities" id="city-input" maxLength={100} ref={input} value={city} onChange={event=>{setCity(event.target.value);setError('');}} placeholder="Try Bangkok or Kyoto" autoComplete="off" aria-invalid={Boolean(error)} aria-describedby={error ? 'search-error' : undefined}/><datalist id="catalog-cities">{options.map(x=><option key={x} value={x}/>)}</datalist></div></div>
          <button className="button primary" type="submit"><Icon name="search" size={18}/> Find stays</button>
        </form>
        {error && <p className="field-error" role="alert" id="search-error">{error}</p>}
        <div className="quick-search"><span>START WITH</span>{featured.map(p=><button className="chip" onClick={()=>onSearch(p)} key={p.city}>{p.city}</button>)}</div>
        {status==='failed' && <div className="catalog-alert" role="status">{limit?'City lookups are rate-limited.':'The full city list is unavailable.'} <Retry at={limit} onRetry={()=>setRetry(n=>n+1)} label="Retry city list"/></div>}
        {status==='pending' && <p className="catalog-pending" role="status">Loading the city catalog…</p>}
      </div>
      <figure className="hero-photo"><Photo place={featured[0]} hero/><figcaption><span className="image-pin"><Icon name="pin" size={18}/></span><div><strong>Bangkok, Thailand</strong><small>Chao Phraya waterways</small></div><span className="figure-index" aria-hidden="true">FIELD NOTES / 01</span></figcaption></figure>
    </section>
    <section className="featured layout" aria-labelledby="explore-title">
      <div className="section-head"><div><p className="eyebrow"><i/> IN THE DESTINATION EDIT</p><h2 id="explore-title">Places worth a closer look</h2><p>Explore city guides and the separate, non-bookable example catalogue.</p></div><button className="button subtle" onClick={onHistory}><Icon name="history" size={17}/> Recent searches</button></div>
      <div className="feature-grid">
        {featured.map((place,index)=><article className="destination-card" key={place.city}>
          <div className={`card-image photo-${place.photo}`}><Photo place={place}/><span aria-hidden="true">0{index+1}</span></div>
          <div className="destination-copy"><p className="eyebrow">{place.country} <b aria-hidden="true">•</b> {place.theme}</p><h3>{place.city}</h3><p>{place.description}</p><button className="stretched" onClick={()=>onSearch(place)} aria-label={`Explore ${place.city}`}><Icon name="diagonal" size={22}/></button></div>
        </article>)}
      </div>
      <aside className="data-note"><Icon name="info" size={18}/><span><strong>Research, not reservations.</strong> Catalog listings, prices and ratings are examples, not live rates or availability.</span></aside>
    </section>
  </>;
}

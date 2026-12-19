import {useEffect,useState} from 'react';
import {partialDestinations, searchCities} from './client';
import {Icon} from './icons';

const TIER_TONE = {1:'good',2:'warn',3:'plain'};

/** Search the whole catalogue. Every row says which evidence stands behind it. */
export default function Explore({onSearch,onHistory}) {
  const [query,setQuery]=useState('');
  const [state,setState]=useState({status:'idle',cities:[]});
  const [partials,setPartials]=useState({});
  useEffect(()=>{
    const controller=new AbortController();
    partialDestinations(controller.signal)
      .then(rows=>setPartials(Object.fromEntries(rows.map(row=>[String(row.name).toLowerCase(),row]))))
      .catch(()=>setPartials({}));
    return ()=>controller.abort();
  },[]);
  useEffect(()=>{
    const text=query.trim();
    if(text.length<2){setState({status:'idle',cities:[]});return;}
    const controller=new AbortController();
    const timer=setTimeout(()=>{
      setState(previous=>({...previous,status:'loading'}));
      searchCities(text,controller.signal)
        .then(data=>setState({status:'done',cities:data.cities}))
        .catch(error=>{if(error.name!=='AbortError')setState({status:'error',cities:[],message:error.message});});
    },220);
    return ()=>{clearTimeout(timer);controller.abort();};
  },[query]);
  return <section className="workspace layout" aria-labelledby="explore-heading">
    <header className="workspace-top">
      <p className="eyebrow"><i/> EXPLORE THE CATALOGUE</p>
      <h1 id="explore-heading" tabIndex={-1}>Where do you want to go?</h1>
      <p>Search every place the dataset holds. Each result says what the evidence behind it is: a city record prices a whole trip, a country estimate is labelled as an estimate, and where neither exists the row says a provider is needed.</p>
    </header>
    <label className="visually-hidden" htmlFor="explore-query">Search a destination</label>
    <input id="explore-query" type="search" value={query} placeholder="Search a city or a country" autoComplete="off"
      onChange={event=>setQuery(event.target.value)}/>
    {state.status==='loading'&&<p className="catalog-pending" role="status">Searching the catalogue…</p>}
    {state.status==='error'&&<p className="ask-error" role="alert">{state.message}</p>}
    {state.status==='done'&&state.cities.length===0&&<p className="city-empty">No place in the catalogue matches “{query}”.</p>}
    {state.cities.length>0&&<ul className="city-results explore-results">
      {state.cities.map(city=><li key={`${city.id}-${city.name}`}>
        <button type="button" onClick={()=>onSearch(city)}>
          <span className="city-name">{city.name}</span>
          <span className="city-country">{city.country}</span>
          <span className="chip" data-tone={TIER_TONE[city.evidence_tier]}>{city.evidence_label}</span>
          {city.starting_price?.priced
            ? <span className="city-price">cheapest documented plan from ₹{Math.round(city.starting_price.floor_paise/100).toLocaleString('en-IN')}</span>
            : <span className="city-price">no city record yet</span>}
          <Icon name="arrow" size={18}/>
        </button>
        {partials[String(city.name).toLowerCase()]&&(()=>{const part=partials[String(city.name).toLowerCase()];return <p className="partial-note">
          {part.status==='candidate'
            ? 'Every line the engine needs is read for this city, but it is not in the priced catalogue yet.'
            : <><strong>Partly read.</strong> Priced: {(part.gates_passed.join(', ')||'nothing yet').replaceAll('_',' ')}. Missing: {part.missing_parts.join(', ').replaceAll('_',' ')}.{part.missing_parts[0]&&part.next_steps?.[part.missing_parts[0]]?` What would price it: ${part.next_steps[part.missing_parts[0]]}.`:''}</>}
        </p>;})()}
      </li>)}
    </ul>}
    {state.status==='done'&&state.cities.length>0&&<p className="help-copy explore-note">Choosing a place opens the budget planner with it filled in. The planner starts from its own default budget of ₹5,000 for 2 travellers over 3 days, and you change it there before anything is priced.</p>}
    <div className="explore-history">
      <button className="button subtle" type="button" onClick={onHistory}><Icon name="history" size={17}/> Recent searches</button>
    </div>
  </section>;
}

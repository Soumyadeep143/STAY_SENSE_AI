import {useEffect,useState} from 'react';
import {partialDestinations,planDestinations,searchCities} from './client';
import {Icon} from './icons';

const TIER_TONE = {1:'good',2:'warn',3:'plain'};
const GATES = 5;
const rupees = paise => `₹${Math.round(paise/100).toLocaleString('en-IN')}`;

/** Search the whole catalogue. Every row says which evidence stands behind it. */
export default function Explore({onSearch,onHistory}) {
  const [query,setQuery]=useState('');
  const [state,setState]=useState({status:'idle',cities:[]});
  const [partials,setPartials]=useState({});
  const [board,setBoard]=useState({status:'loading',priced:[],partials:[]});
  const [budget,setBudget]=useState(15000);
  useEffect(()=>{
    const controller=new AbortController();
    partialDestinations(controller.signal)
      .then(rows=>setPartials(Object.fromEntries(rows.map(row=>[String(row.name).toLowerCase(),row]))))
      .catch(()=>setPartials({}));
    return ()=>controller.abort();
  },[]);
  useEffect(()=>{
    const controller=new AbortController();
    Promise.all([
      planDestinations(controller.signal).catch(()=>[]),
      partialDestinations(controller.signal).catch(()=>[]),
    ]).then(([destinations,parts])=>{
      const list=Array.isArray(destinations)?destinations:(destinations?.destinations||[]);
      const priced=list
        .filter(row=>row.starting_price?.priced)
        .map(row=>({...row,floor:row.starting_price.floor_paise}))
        .sort((a,b)=>a.floor-b.floor);
      const ranked=(parts||[])
        .map(row=>({...row,passed:(row.gates_passed||[]).length}))
        .sort((a,b)=>b.passed-a.passed||(a.missing_parts||[]).length-(b.missing_parts||[]).length||String(a.name).localeCompare(String(b.name)));
      setBoard({status:'done',priced,partials:ranked});
    }).catch(()=>setBoard({status:'error',priced:[],partials:[]}));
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
  const amount=Number(budget)||0;
  const inside=board.priced.filter(row=>row.floor<=amount*100);
  const outside=board.priced.filter(row=>row.floor>amount*100);
  return <section className="workspace layout" aria-labelledby="explore-heading">
    <header className="workspace-top">
      <p className="eyebrow"><i/> EXPLORE THE CATALOGUE</p>
      <h1 id="explore-heading" tabIndex={-1}>Where can you actually go?</h1>
      <p>Every place the dataset holds, ranked by what it can price for your money. A city in the first group prices the whole trip end to end. A city below it is partly read: it says how much of the trip has a dated source, and it is not priced as a destination until the rest is read.</p>
    </header>
    <div className="budget-board">
      <div className="board-head">
        <label htmlFor="board-budget">Your budget</label>
        <span className="board-amount">₹</span>
        <input id="board-budget" type="number" min="1000" step="500" inputMode="numeric" value={budget}
          onChange={event=>setBudget(event.target.value)}/>
        <span className="board-for">for 2 travellers over 3 days</span>
      </div>
      {board.status==='loading'&&<p className="catalog-pending" role="status">Reading what the catalogue can price…</p>}
      {board.status==='error'&&<p className="ask-error" role="alert">The catalogue did not answer. The search below still works.</p>}
      {board.status==='done'&&<>
        <p className="board-summary">{inside.length
          ? `${inside.length} ${inside.length===1?'city prices':'cities price'} the whole trip inside ${rupees(amount*100)}.${outside.length?` ${outside.length===1?'One more is priced but starts':`${outside.length} more are priced but start`} above it.`:''}`
          : `No city prices a whole trip inside ${rupees(amount*100)}. The partly read cities below are the nearest to complete.`}</p>
        <h2 className="board-group">Priced end to end</h2>
        <ul className="city-results board-rows">
          {[...inside,...outside].map(row=><li key={row.id}>
            <button type="button" onClick={()=>onSearch({name:row.name,country:row.country})}>
              <span className="city-name">{row.name}</span>
              <span className="city-country">{row.region||row.country}</span>
              <span className="chip" data-tone={row.floor<=amount*100?'good':'plain'}>{row.floor<=amount*100?'inside your budget':`${rupees(row.floor-amount*100)} over`}</span>
              <span className="city-price">from {rupees(row.floor)}</span>
              <Icon name="arrow" size={18}/>
            </button>
            {row.missing_data?.length>0&&<p className="partial-note">Priced with a gap: {row.missing_data.join(', ').replaceAll('_',' ')} is unpriced, and the total says so.</p>}
          </li>)}
        </ul>
        <h2 className="board-group">Partly read, not priced as a destination</h2>
        <ul className="city-results board-rows">
          {board.partials.map(row=><li key={row.id}>
            <div className="board-row">
              <span className="city-name">{row.name}</span>
              <span className="chip" data-tone={row.passed>=4?'warn':'plain'}>{row.passed} of {GATES} lines priced</span>
              <span className="city-price">{row.missing_parts?.length?`missing ${row.missing_parts.map(part=>String(part).replaceAll('_',' ')).join(', ')}`:'awaiting publication'}</span>
            </div>
            {row.missing_parts?.[0]&&row.next_steps?.[row.missing_parts[0]]&&<p className="partial-note">{row.next_steps[row.missing_parts[0]]}</p>}
          </li>)}
          {board.partials.length===0&&<li className="city-empty">Every city the collector has read is now priced end to end.</li>}
        </ul>
      </>}
    </div>
    <label className="visually-hidden" htmlFor="explore-query">Search a destination</label>
    <input id="explore-query" type="search" value={query} placeholder="Search any city or country in the catalogue" autoComplete="off"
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

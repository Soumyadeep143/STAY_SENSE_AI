import {lazy,Suspense,useEffect,useRef,useState} from 'react';
import {CatalogRateLimit,accountMe,askTrip,estimateCountry,featuredDestinations,planBudget,planDestinations,saveTrip,recheckSource,searchCities} from './client';
import {Retry} from './Retry';
import {Icon} from './icons';
const BudgetMap=lazy(()=>import('./BudgetMap'));

const money = paise => `₹${new Intl.NumberFormat('en-IN',{maximumFractionDigits:0}).format(Math.round(paise/100))}`;
const span = (low,high) => low===high ? money(low) : `${money(low)} – ${money(high)}`;
const STATUS = {official_published:'Published tariff',third_party_listed:'Dated listing',indicative:'Estimate',country_estimate:'Country estimate',live:'Live price'};

/** A licensed photograph, lazy-loaded, with a fallback that never fakes one. */
function Picture({image,className,sizes='(max-width:659px) 92vw, 460px'}) {
  const [failed,setFailed]=useState(false);
  if(!image)return null;
  if(failed)return <div className={`picture-fallback ${className||''}`} role="img" aria-label={`${image.subject}. The photograph could not load.`}><span>Photograph could not load</span></div>;
  return <img className={className} src={image.src} srcSet={image.srcset} sizes={sizes} width={image.width} height={image.height}
    alt={image.caption||image.subject} loading="lazy" decoding="async" onError={()=>setFailed(true)}/>;
}

/** The credit line that must travel with every photograph. */
function Credit({image}) {
  if(!image?.credit)return null;
  const c=image.credit;
  return <p className="credit"><a href={c.file_page} target="_blank" rel="noreferrer">{c.author}</a> · <a href={c.licence_url} target="_blank" rel="noreferrer">{c.licence}</a> · {c.source}</p>;
}

/** The credit line under a home card photograph. A card is a button, so the links sit outside it. */
function CardCredit({image}) {
  if(!image?.credit)return null;
  const c=image.credit;
  return <p className="home-card-credit"><a href={c.file_page} target="_blank" rel="noreferrer">{c.author}</a> · <a href={c.licence_url} target="_blank" rel="noreferrer">{c.licence}</a> · {c.source}</p>;
}

const MODE_ICON = {
  train:<><rect x="5" y="3" width="14" height="13" rx="3"/><path d="M5 10h14M9 16l-2 4m8-4 2 4"/></>,
  bus:<><rect x="4" y="4" width="16" height="12" rx="2"/><path d="M4 10h16M8 16v3m8-3v3"/></>,
  flight:<path d="M3 13h18M8 13 5 6h3l4 7m4 0 3-7h3l-4 7M3 17h18"/>,
};
function ModeIcon({mode}) {
  const parts=String(mode).split('+');
  return <span className="mode-icon" aria-hidden="true">{parts.map((part,index)=><svg key={part+index} viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">{MODE_ICON[part]||MODE_ICON.bus}</svg>)}</span>;
}
const CATEGORY_ICON = {
  transport:<><rect x="4" y="4" width="16" height="12" rx="2"/><path d="M4 10h16M8 16v3m8-3v3"/></>,
  accommodation:<><path d="M3 19v-9m0 5h18v4M7 11h4a3 3 0 0 1 3 3v1"/></>,
  food:<><path d="M4 11h16a8 8 0 0 1-16 0Zm8 8v2"/></>,
  local_transport:<><rect x="3" y="8" width="13" height="7" rx="2"/><path d="M16 11h3l2 4h-5M6 15v2m7-2v2"/></>,
  sightseeing:<><path d="m3 20 6-9 4 5 2-3 6 7H3Z"/><circle cx="8" cy="6" r="2"/></>,
};
const STATE_TONE = {within_budget:'good',tight:'warn',over_budget:'warn',not_feasible:'bad',not_estimated:'plain'};

function Verdict({plan,budgetTotal}) {
  const state=plan.feasibility.state, floor=plan.totals.floor_paise, expected=plan.totals.expected_paise;
  const days=plan.days, nights=plan.nights, travellers=plan.travellers, name=plan.destination.name;
  const deficit=plan.budget.deficit_vs_floor_paise;
  const sentences={
    within_budget:`${name} fits. ${travellers} ${travellers===1?'traveller':'travellers'} over ${days} days costs about ${money(expected)} at the upper end of the documented range, leaving ${money(budgetTotal-expected)} of your ${money(budgetTotal)}.`,
    tight:`${name} fits only at the cheapest documented end: ${money(floor)} to ${money(expected)} against your ${money(budgetTotal)}. There is no room for a surprise on this trip.`,
    over_budget:`${name} is over budget at ${days} days. The cheapest documented plan is ${money(floor)}, which is ${money(deficit)} more than your ${money(budgetTotal)}. A shorter stay does fit, listed below.`,
    not_feasible:`${name} is not feasible on this budget. The cheapest documented plan for ${travellers} ${travellers===1?'traveller':'travellers'} over ${days} days is ${money(floor)}, which is ${money(deficit)} more than your ${money(budgetTotal)}.`,
  };
  return <section className="verdict" data-state={state} aria-live="polite">
    <p className="eyebrow"><i/> {plan.destination.name.toUpperCase()} · {days} DAYS · {travellers} {travellers===1?'TRAVELLER':'TRAVELLERS'}</p>
    <h2>{plan.feasibility.label}</h2>
    <p>{sentences[state]}</p>
    <dl className="verdict-figures">
      <div><dt>Cheapest documented plan</dt><dd>{money(floor)}</dd></div>
      <div><dt>Typical documented plan</dt><dd>{money(expected)}</dd></div>
      <div><dt>Per person, cheapest</dt><dd>{money(plan.per_person.floor_paise)}</dd></div>
      <div><dt>Your budget</dt><dd>{money(budgetTotal)}</dd></div>
      {plan.destination.image&&<div className="verdict-photo-slot"><figure className="verdict-photo">
        <Picture image={plan.destination.image} className="verdict-image" sizes="(max-width:659px) 92vw, 620px"/>
        <figcaption>{plan.destination.image.subject} · destination photograph<Credit image={plan.destination.image}/></figcaption>
      </figure></div>}
    </dl>
  </section>;
}

function DurationWarning({plan}) {
  const d=plan.duration;
  if(d.cheapest_fits_window)return null;
  const fastest=plan.transport.options.reduce((a,b)=>a.duration_hours<=b.duration_hours?a:b);
  return <p className="budget-alert" role="status">
    <Icon name="info" size={17}/> The cheapest journey is {d.cheapest_round_trip_hours} hours of travel each way, and a {plan.days}-day trip leaves {d.trip_window_hours} hours in total. {fastest.fits_trip_window?`${fastest.label} fits the window at ${fastest.duration_hours} hours each way, but costs ${span(fastest.per_person_one_way_low_paise,fastest.per_person_one_way_high_paise)} per person one way.`:'No option in the dataset fits this trip length.'}
  </p>;
}

function CostLines({plan}) {
  return <section className="budget-block" aria-labelledby="cost-heading">
    <div className="block-head">
      <h3 id="cost-heading">Cost breakdown</h3>
      <p className="help-copy">Each row shows the range for this party, the figure the source publishes, and how strong that source is. Contingency is {plan.contingency_percent} per cent.</p>
    </div>
    <ol className="cost-list">
      {plan.lines.map(line=>{
        const image=line.image||line.area_image;
        return <li className="cost-row" key={`${line.category}-${line.label}`}>
          <div className="cost-thumb">
            {image?<Picture image={image} className="cost-thumb-image" sizes="88px"/>
              :<span className="cost-thumb-empty" aria-hidden="true"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">{CATEGORY_ICON[line.category]||CATEGORY_ICON.sightseeing}</svg></span>}
          </div>
          <div className="cost-main">
            <p className="cost-name">{line.label}<span className="status-chip" data-status={line.status}>{STATUS[line.status]}</span></p>
            <p className="cost-basis">{line.basis}</p>
            {line.image_note&&<p className="cost-basis line-note">{line.image_note}</p>}
            {image&&<p className="cost-photo"><span className="photo-label">{image.label}</span><Credit image={image}/></p>}
          </div>
          <div className="cost-money">
            <p className="cost-range">{span(line.amount_low_paise,line.amount_high_paise)}</p>
            {line.published?.length>0&&<p className="cost-published">Published {line.published.map(item=>item.text).join(' + ')}</p>}
            <p className="cost-source"><a href={line.source.url} target="_blank" rel="noreferrer">{line.source.publisher}</a> <span className="src-date">read {line.source.retrieved_at}</span></p>
            {line.verification && !['unchanged','not_checked'].includes(line.verification.status) && <p className="verify-flag" data-status={line.verification.status}>{line.verification.label}{line.verification.changed_figures?.length ? `: ${line.verification.changed_figures.join(', ')}` : ''}</p>}
          </div>
          {line.verification && !['unchanged','not_checked'].includes(line.verification.status) && <Recheck url={line.source.url}/>}
        </li>;
      })}
      <li className="cost-row total-row">
        <div className="cost-thumb cost-thumb-total"><span className="cost-thumb-empty" aria-hidden="true"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"><path d="M5 7h14M5 12h9M5 17h6"/></svg></span></div>
        <div className="cost-main">
          <p className="cost-name">Contingency and total<span className="status-chip" data-status="indicative">Calculated</span></p>
          <p className="cost-basis">{plan.contingency_percent} per cent added to the subtotal, cheapest documented plan to typical documented plan. Engine v1.0.0, integer paise.</p>
        </div>
        <div className="cost-money">
          <p className="cost-range">{span(plan.totals.floor_paise,plan.totals.expected_paise)}</p>
          <p className="cost-published">Not a quote</p>
        </div>
      </li>
    </ol>
  </section>;
}

function Transport({plan}) {
  return <section className="budget-block" aria-labelledby="transport-heading">
    <h3 id="transport-heading">Ways to get there</h3>
    <p className="help-copy">Every fare below is a dated public listing, not a live fare or a seat check. {plan.transport.any_option_fits_window?'At least one option fits your trip length.':'None of these options fits your trip length.'}</p>
    <ul className="transport-list">
      {plan.transport.options.map(option=><li key={option.id} data-cheapest={option.id===plan.transport.cheapest_option_id}>
        <div className="transport-head"><span className="transport-title"><ModeIcon mode={option.mode}/><strong>{option.label}</strong></span>{option.id===plan.transport.cheapest_option_id&&<span className="status-chip" data-status="indicative">Cheapest</span>}</div>
        <dl>
          <div><dt>Per person, one way</dt><dd>{span(option.per_person_one_way_low_paise,option.per_person_one_way_high_paise)}</dd></div>
          <div><dt>Return for {plan.travellers}</dt><dd>{span(option.return_total_low_paise,option.return_total_high_paise)}</dd></div>
          <div><dt>Each way</dt><dd>{option.duration_hours} h</dd></div>
          <div><dt>Fits {plan.days} days</dt><dd>{option.fits_trip_window?'Yes':'No'}</dd></div>
        </dl>
        <div className="transport-body">
          {option.image&&<figure className="transport-photo">
            <Picture image={option.image} className="mode-image" sizes="(max-width:659px) 40vw, 150px"/>
            <figcaption><span className="photo-label">{option.image.label}</span><Credit image={option.image}/></figcaption>
          </figure>}
          <ol className="transport-legs">{option.legs.map(leg=><li key={leg}>{leg}</li>)}</ol>
        </div>
        <p className="cost-basis">{option.basis}</p>
      </li>)}
    </ul>
  </section>;
}

function TripMap({plan}) {
  if(!plan.map?.stops?.length)return null;
  return <section className="budget-block" aria-labelledby="map-heading">
    <h3 id="map-heading">Where the stops are</h3>
    <p className="help-copy">Coordinates from Wikidata, tiles from OpenStreetMap. Pins exist only for places whose coordinates are recorded.</p>
    <Suspense fallback={<p className="help-copy" role="status">Loading the map…</p>}><BudgetMap mapData={plan.map}/></Suspense>
  </section>;
}

function Providers({providers}) {
  if(!providers)return null;
  const rows=[['places',providers.places],['stays',providers.stays]];
  return <section className="budget-block" aria-labelledby="providers-heading">
    <h3 id="providers-heading">What needs a provider</h3>
    <ul className="provider-list">{rows.map(([key,provider])=><li key={key} data-status={provider.status}>
      <strong>{key==='places'?'Place photos, hours and ratings':'Property photos, rates and availability'}</strong>
      <span className="status-chip" data-status={provider.status==='configured'?'official_published':'indicative'}>{provider.status==='configured'?'Configured':'Not connected'}</span>
      <p>{provider.message}</p>
      <p className="cost-basis">Would return: {provider.would_return.join(', ')} · needs {provider.requires}</p>
    </li>)}</ul>
  </section>;
}

function Adjustments({adjustments}) {
  if(!adjustments?.length)return null;
  return <section className="budget-block" aria-labelledby="adjust-heading">
    <h3 id="adjust-heading">What would bring this inside your budget</h3>
    <ul className="adjust-list">{adjustments.map(idea=><li key={idea.action}><strong>{idea.action}</strong><span>{money(idea.saves_paise)} saved{idea.covers_deficit?', which closes the gap':''}. {idea.note}</span></li>)}</ul>
  </section>;
}

function Alternatives({rows,budgetTotal}) {
  if(!rows?.length)return null;
  return <section className="budget-block" aria-labelledby="alt-heading">
    <h3 id="alt-heading">Destinations priced for the same budget</h3>
    <p className="help-copy">Same travellers, same number of days, same {money(budgetTotal)}. Ranked by the cheapest documented plan.</p>
    <ul className="alt-list">{rows.map(row=><li key={row.id} data-state={row.state}>
      {row.image&&<figure className="alt-photo"><Picture image={row.image} className="alt-image" sizes="200px"/><figcaption><Credit image={row.image}/></figcaption></figure>}
      <div><strong>{row.name}</strong><span className="alt-region">{row.region}</span></div>
      <div className="alt-figures"><span>{money(row.floor_paise)} to {money(row.expected_paise)}</span><span className="status-chip" data-status={row.state==='within_budget'?'official_published':'indicative'}>{row.label}</span></div>
      <p className="cost-basis">{row.max_nights_that_fit?`Inside ${money(budgetTotal)} at up to ${row.max_nights_that_fit} night${row.max_nights_that_fit===1?'':'s'} (${row.max_nights_that_fit+1} days).`:`Not affordable at this budget even for one night (${money(row.shortfall_paise)} short).`}</p>
    </li>)}</ul>
  </section>;
}

const FIELD_LABEL = {origin:'from',destination:'to',budget:'budget',travellers:'travellers',days:'days'};
const GAP_LABEL = {food:'food',local_transport:'local transport',sightseeing:'sightseeing',stays:'stay prices',transport:'transport'};
const gaps = list => (list||[]).map(gap=>GAP_LABEL[gap]||gap).join(', ');

/** What the reader took from the traveller's words, phrase by phrase. */
function Reading({items}) {
  if(!items?.length)return null;
  return <ul className="ask-reading">
    {items.map(item=><li key={item.field}>
      <span className="ask-field">{FIELD_LABEL[item.field]||item.field}</span>
      <strong>{item.field==='budget'?money(item.value*100):item.value}</strong>
      <span className="ask-phrase">from “{item.phrase}”{item.basis==='nights'?' (nights read as days)':''}</span>
    </li>)}
  </ul>;
}

/**
 * The conversational entry: a trip written in plain words. The reading is shown
 * back so the traveller can see what was taken from their sentence, and every
 * amount still comes from the engine.
 */
function AskBox({value,onChange,onSubmit,state,onUseExample}) {
  const busy=state.status==='loading';
  const data=state.data;
  return <section className="ask-box" aria-labelledby="ask-heading">
    <h2 id="ask-heading">Or describe the trip in your own words</h2>
    <form className="ask-form" onSubmit={onSubmit}>
      <label htmlFor="ask-input" className="visually-hidden">Describe your trip</label>
      <textarea id="ask-input" rows={2} value={value} placeholder="From Bangalore to Manali with a friend, ₹5,000, 3 days"
        onChange={onChange} disabled={busy}/>
      <button className="button primary" type="submit" disabled={busy||value.trim().length<2}>{busy?'Reading…':'Plan it'}</button>
    </form>
    <p className="ask-note">Read by fixed rules, not a language model, so it never invents a city, a number or a fare. Anything it cannot read is asked for once, below.</p>
    {state.status==='error'&&<p className="ask-error" role="alert">{state.message} <button type="button" className="button subtle" onClick={onSubmit}>Try again</button></p>}
    {data&&<div className="ask-answer" data-status={data.status}>
      <p className="ask-answer-head">{data.status==='success'?'Read, and priced by the engine:':'Read from your sentence:'}</p>
      <Reading items={data.reading}/>
      {data.status==='needs_more'&&<p className="ask-question"><Icon name="info" size={17}/> {data.question.text}</p>}
      {data.status!=='success'&&data.note&&<p className="ask-question"><Icon name="info" size={17}/> {data.note}</p>}
      {data.status==='unknown_destination'&&<ul className="ask-alternatives">
        {data.alternatives.map(item=><li key={item.name}>
          <strong>{item.name}</strong>
          {item.starting_price?.priced
            ?<span> from {money(item.starting_price.floor_paise)} for 2 travellers, 3 days</span>
            :<span> not priced: {item.missing_data.length?`${gaps(item.missing_data)} missing`:'no full cost record'}</span>}
        </li>)}
      </ul>}
    </div>}
    <p className="ask-examples">Try: <button type="button" className="ask-chip" onClick={()=>onUseExample('I am travelling from Bangalore to Manali with a friend. My budget is ₹5,000 for 3 days.')}>the Manali trip</button> or <button type="button" className="ask-chip" onClick={()=>onUseExample('I want to go from Bangalore to Goa with three friends. We have ₹15,000 total for 4 days.')}>the Goa sentence</button></p>
  </section>;
}

const TIER_TONE = {1:'good',2:'warn',3:'plain'};

/** Search any destination in the world; each result says which evidence it has. */
function CitySearch({onPick}) {
  const [query,setQuery]=useState('');
  const [state,setState]=useState({status:'idle',cities:[]});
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
  return <section className="city-search" aria-labelledby="city-search-heading">
    <div className="block-head">
      <h2 id="city-search-heading">Anywhere in the world</h2>
      <p className="help-copy">Every result says what the evidence behind it is. City sources price the trip; a country estimate is labelled as one; where neither exists the row says a provider is needed.</p>
    </div>
    <label className="visually-hidden" htmlFor="city-input">Search a destination</label>
    <input id="city-input" type="search" value={query} placeholder="Search a city or a country" autoComplete="off"
      onChange={event=>setQuery(event.target.value)}/>
    {state.status==='error'&&<p className="ask-error" role="alert">{state.message}</p>}
    {state.status==='done'&&state.cities.length===0&&<p className="city-empty">No place in the catalogue matches “{query}”.</p>}
    {state.cities.length>0&&<ul className="city-results">
      {state.cities.map(city=><li key={`${city.id}-${city.name}`}>
        <button type="button" onClick={()=>onPick(city)}>
          <span className="city-name">{city.name}</span>
          <span className="city-country">{city.country}</span>
          <span className="chip" data-tone={TIER_TONE[city.evidence_tier]}>{city.evidence_label}</span>
          {city.starting_price?.priced&&<span className="city-price">from {money(city.starting_price.floor_paise)}</span>}
        </button>
      </li>)}
    </ul>}
  </section>;
}

/** The country estimate for a place with no cost record, labelled as an estimate. */
function CountryEstimate({city, travellers, days}) {
  const [state,setState]=useState({status:'idle'});
  if(!city)return null;
  const run=async()=>{
    setState({status:'loading'});
    try{setState({status:'done',data:await estimateCountry(city.name, travellers, days)});}
    catch(error){setState({status:'error',message:error.message});}
  };
  const data=state.data;
  return <div className="estimate">
    {state.status!=='done'&&<button type="button" className="button subtle" onClick={run} disabled={state.status==='loading'}>
      {state.status==='loading'?'Estimating…':'Estimate the cost of being there'}
    </button>}
    {state.status==='error'&&<p className="ask-error" role="alert">{state.message}</p>}
    {data?.status==='ok'&&<>
      <p className="estimate-label">{data.label}</p>
      <ul className="estimate-lines">
        {data.lines.map(line=><li key={line.category}>
          <span>{line.label}</span>
          <strong>{money(line.amount_low_paise)} – {money(line.amount_high_paise)}</strong>
          <span className="estimate-basis">{line.basis}</span>
        </li>)}
      </ul>
      <p className="estimate-excluded"><Icon name="info" size={16}/> {data.excluded.international_transport}</p>
      <p className="estimate-source">Country index {data.country_index}× India · {data.index_source.name}, read {data.index_source.retrieved_at}</p>
      {data.live&&<p className="estimate-live" data-applied={data.live.applied}>{data.live.note}</p>}
    </>}
    {data?.status&&data.status!=='ok'&&<p className="ask-question"><Icon name="info" size={17}/> {data.message}</p>}
  </div>;
}

export default function Budget() {
  const [form,setForm]=useState({origin:'bengaluru',destination:'manali',amount:'5000',scope:'total',travellers:'2',days:'3'});
  const [places,setPlaces]=useState([]);
  const [result,setResult]=useState(/** @type {{status:string,data?:any,message?:string,retryAt?:number}} */ ({status:'idle'}));
  const [attempt,setAttempt]=useState(0);
  const [ask,setAsk]=useState(/** @type {{text:string,status:string,data?:any,message?:string}} */ ({text:'',status:'idle'}));
  const heading=useRef(null);
  const formRef=useRef(null);
  const [picked,setPicked]=useState(null);

  useEffect(()=>{
    const controller=new AbortController();
    planDestinations(controller.signal).then(r=>setPlaces(r.destinations)).catch(()=>setPlaces([]));
    return ()=>controller.abort();
  },[]);

  // A shared link carries the whole request, so the same plan comes back on any device.
  useEffect(()=>{
    const raw=window.location.hash.replace(/^#/,'');
    const query=raw.includes('?')?raw.slice(raw.indexOf('?')+1):'';
    if(!query)return;
    const params=new URLSearchParams(query);
    const destination=params.get('d');
    if(!destination)return;
    const next={origin:params.get('o')||'bengaluru',destination,amount:params.get('b')||'5000',scope:params.get('s')||'total',travellers:params.get('t')||'2',days:params.get('n')||'3'};
    setForm(next);
    setResult({status:'loading'});
    planBudget({
      origin:next.origin,
      destination:next.destination,
      budget:{amount:Number(next.amount),scope:next.scope},
      travellers:Number(next.travellers),
      days:Number(next.days),
    }).then(data=>{setResult({status:'done',data});requestAnimationFrame(()=>heading.current?.focus());})
      .catch(error=>setResult({status:'error',message:error.message,retryAt:error instanceof CatalogRateLimit?error.retryAt:0}));
  },[]);

  // A trip opened from My itinerary: fill the form the visitor sees, then price it.
  useEffect(()=>{
    let pending=null;
    try { pending=JSON.parse(sessionStorage.getItem('staysense:reopen')||'null'); sessionStorage.removeItem('staysense:reopen'); } catch { pending=null; }
    if(!pending?.destination)return;
    const next={origin:pending.origin||'bengaluru',destination:pending.destination,amount:String(pending.amount??5000),scope:pending.scope||'total',travellers:String(pending.travellers??2),days:String(pending.days??3)};
    setForm(next);
    setResult({status:'loading'});
    planBudget({
      origin:next.origin,
      destination:next.destination,
      budget:{amount:Number(next.amount),scope:next.scope},
      travellers:Number(next.travellers),
      days:Number(next.days),
    }).then(data=>{setResult({status:'done',data});requestAnimationFrame(()=>heading.current?.focus());})
      .catch(error=>setResult({status:'error',message:error.message,retryAt:error instanceof CatalogRateLimit?error.retryAt:0}));
  },[]);

  async function submit(event) {
    event.preventDefault();
    setResult({status:'loading'});
    try {
      const data=await planBudget({
        origin:form.origin,
        destination:form.destination==='any'?null:form.destination,
        budget:{amount:Number(form.amount),scope:form.scope},
        travellers:Number(form.travellers),
        days:Number(form.days),
      });
      setResult({status:'done',data});
      requestAnimationFrame(()=>heading.current?.focus());
    } catch (error) {
      setResult({status:'error',message:error.message,retryAt:error instanceof CatalogRateLimit?error.retryAt:0});
    }
  }
  const field=(key,event)=>setForm(previous=>({...previous,[key]:event.target.value}));

  /** A catalogue row: a priced destination fills the form, anything else says why it cannot. */
  function pickCity(city) {
    setPicked(city);
    if(city.destination_id){
      setForm(previous=>({...previous,destination:city.destination_id}));
      setResult({status:'idle'});
      requestAnimationFrame(()=>formRef.current?.scrollIntoView({block:'center',behavior:'smooth'}));
    }
  }

  /** The traveller's sentence: read it, fill the form from it, then price it. */
  async function submitAsk(event) {
    event?.preventDefault?.();
    const text=ask.text.trim();
    if(text.length<2)return;
    setAsk(previous=>({...previous,status:'loading'}));
    try {
      const data=await askTrip(text);
      const understood=data.understood||{};
      setForm(previous=>({...previous,
        amount:understood.budget?String(understood.budget):previous.amount,
        travellers:understood.travellers?String(understood.travellers):previous.travellers,
        days:understood.days?String(understood.days):previous.days,
        destination:data.request?.destination||previous.destination,
      }));
      setAsk({text,status:'done',data});
      if(data.status==='success'){
        setResult({status:'done',data:data.plan});
        requestAnimationFrame(()=>heading.current?.focus());
      } else {
        // Never leave another trip's verdict under a sentence that was not priced.
        setResult({status:'idle'});
      }
    } catch (error) {
      setAsk(previous=>({...previous,status:'error',message:error.message}));
    }
  }

  /** Open a worked example: fill the form the visitor sees, then run it. */
  function runExample(preset) {
    const next={...form,...preset};
    setForm(next);
    setResult({status:'loading'});
    planBudget({
      origin:next.origin,
      destination:next.destination==='any'?null:next.destination,
      budget:{amount:Number(next.amount),scope:next.scope},
      travellers:Number(next.travellers),
      days:Number(next.days),
    }).then(data=>{setResult({status:'done',data});requestAnimationFrame(()=>heading.current?.focus());})
      .catch(error=>setResult({status:'error',message:error.message,retryAt:error instanceof CatalogRateLimit?error.retryAt:0}));
  }
  const plan=result.data?.plan;
  const budgetTotal=result.data?.request?.budget?.total_paise;

  return <section className="workspace layout budget-planner" aria-labelledby="budget-heading">
    <header className="workspace-top">
      <p className="eyebrow"><i/> BUDGET-FIRST PLANNING</p>
      <h1 id="budget-heading" tabIndex={-1}>Can you actually afford this trip?</h1>
      <p>Give a budget and a destination. The engine adds up transport, stay, food, local travel and entry fees from dated public sources, says whether the trip fits, and shows the gap when it does not.</p>
    </header>

    <AskBox value={ask.text} onChange={event=>setAsk({text:event.target.value,status:'idle'})} onSubmit={submitAsk}
      state={ask} onUseExample={text=>setAsk({text,status:'idle'})}/>

    <CitySearch onPick={pickCity}/>
    {picked&&!picked.destination_id&&<p className="city-picked" role="status">
      <Icon name="info" size={17}/> <strong>{picked.name}, {picked.country}</strong> {picked.evidence_note}
    </p>}
    {picked&&picked.evidence_tier===2&&<div className="city-picked-follow">
      <CountryEstimate city={picked} travellers={Number(form.travellers)||2} days={Number(form.days)||3}/>
    </div>}

    <div className="budget-grid">
      <form className="budget-form" onSubmit={submit} ref={formRef}>
        <label>Starting from
          <select value={form.origin} onChange={e=>field('origin',e)}>
            <option value="bengaluru">Bengaluru</option>
          </select>
        </label>
        <label>Destination
          <select value={form.destination} onChange={e=>field('destination',e)}>
            <option value="any">Not sure, show me what fits</option>
            {places.map(place=><option key={place.id} value={place.id}>{place.name}{place.missing_data.length?' (pricing incomplete)':''}</option>)}
            {!places.some(place=>place.id==='manali')&&<option value="manali">Manali</option>}
            {!places.some(place=>place.id==='mysore')&&<option value="mysore">Mysuru</option>}
            {!places.some(place=>place.id==='hampi')&&<option value="hampi">Hampi</option>}
            {!places.some(place=>place.id==='coorg')&&<option value="coorg">Madikeri (Coorg)</option>}
          </select>
        </label>
        <div className="budget-row">
          <label>Budget (₹)
            <input type="number" min="1" max="10000000" step="1" inputMode="numeric" value={form.amount} onChange={e=>field('amount',e)} required/>
          </label>
          <label>Budget covers
            <select value={form.scope} onChange={e=>field('scope',e)}>
              <option value="total">Whole group</option>
              <option value="per_person">Per person</option>
            </select>
          </label>
        </div>
        <div className="budget-row">
          <label>Travellers
            <input type="number" min="1" max="12" step="1" inputMode="numeric" value={form.travellers} onChange={e=>field('travellers',e)} required/>
          </label>
          <label>Days
            <input type="number" min="2" max="21" step="1" inputMode="numeric" value={form.days} onChange={e=>field('days',e)} required/>
          </label>
        </div>
        <button className="button primary" type="submit" disabled={result.status==='loading'}>{result.status==='loading'?'Calculating…':'Check this trip'}</button>
        <p className="help-copy">No live fares, no availability checks and no bookings. The engine refuses to invent a price: where the data is missing it says so.</p>
      </form>

      <div className="budget-results" aria-busy={result.status==='loading'}>
        <h2 className="sr-only" tabIndex={-1} ref={heading}>Budget result</h2>
        {result.status==='idle' && <Home places={places} onExample={runExample} onPick={pickCity}/>}
        {result.status==='loading' && <div className="empty-box" role="status"><p>Adding up transport, stay, food and entry fees…</p><div className="skeleton"/><div className="skeleton"/></div>}
        {result.status==='error' && <div className="empty-box" role="alert"><h3>The budget engine did not answer</h3><p>{result.message}</p><Retry primary at={result.retryAt} onRetry={()=>setAttempt(attempt+1)} label="Try again"/></div>}
        {result.status==='done' && result.data?.status==='incomplete_data' && <div className="empty-box"><h3>Not enough data to price this</h3><p>{result.data.message}</p><Alternatives rows={result.data.alternatives} budgetTotal={budgetTotal}/></div>}
        {result.status==='done' && plan && <>
          <TripDashboard data={result.data} plan={plan} budgetTotal={budgetTotal}/>
        </>}
        {result.status==='done' && !plan && result.data?.status==='ok' && <Alternatives rows={result.data.alternatives} budgetTotal={budgetTotal}/>}
      </div>
    </div>
  </section>;
}


const TABS = [
  ['overview', 'Overview'],
  ['transport', 'Transport'],
  ['stays', 'Stays'],
  ['food', 'Food'],
  ['attractions', 'Attractions'],
  ['itinerary', 'Itinerary'],
  ['budget', 'Budget'],
  ['map', 'Map'],
];

/** A provider gap, stated as what the panel would hold once the key exists. */
function ProviderGap({title, provider}) {
  if (!provider) return null;
  return <div className="provider-gap" data-status={provider.status}>
    <p className="eyebrow"><i/> NOT CONNECTED</p>
    <strong>{title}</strong>
    <p>{provider.message}</p>
    <p className="cost-basis">Would contain: {provider.would_return.join(', ')}. Needs {provider.requires}.</p>
  </div>;
}

function OverviewPanel({data, plan}) {
  return <>
    <Verdict plan={plan} budgetTotal={data.request.budget.total_paise}/>
    <DurationWarning plan={plan}/>
    <Adjustments adjustments={data.adjustments}/>
    <Alternatives rows={data.alternatives} budgetTotal={data.request.budget.total_paise}/>
    <Providers providers={data.providers}/>
  </>;
}

function TransportPanel({plan}) {
  const options = plan.transport.options;
  return <section className="budget-block">
    <div className="block-head">
      <h3>Every way there, side by side</h3>
      <p className="help-copy">Every fare is a dated public listing, not a live fare or a seat check. Times are the documented journey length, not a timetable.</p>
    </div>
    <div className="mode-grid">
      {options.map(option => <article className="mode-card" key={option.id} data-cheapest={option.id === plan.transport.cheapest_option_id}>
        {option.image && <figure className="mode-photo">
          <Picture image={option.image} className="mode-image" sizes="(max-width:659px) 92vw, 300px"/>
          <figcaption><span className="photo-label">{option.image.label}</span><Credit image={option.image}/></figcaption>
        </figure>}
        <div className="mode-head">
          <ModeIcon mode={option.mode}/>
          <strong>{option.label}</strong>
          {option.id === plan.transport.cheapest_option_id && <span className="status-chip" data-status="indicative">Cheapest</span>}
        </div>
        <dl className="mode-figures">
          <div><dt>Each way</dt><dd>{option.duration_hours} h</dd></div>
          <div><dt>Changes</dt><dd>{Math.max(0, option.legs.length - 1)}</dd></div>
          <div><dt>Per person, one way</dt><dd>{span(option.per_person_one_way_low_paise, option.per_person_one_way_high_paise)}</dd></div>
          <div><dt>Return for {plan.travellers}</dt><dd>{span(option.return_total_low_paise, option.return_total_high_paise)}</dd></div>
          <div><dt>Fits {plan.days} days</dt><dd>{option.fits_trip_window ? 'Yes' : 'No'}</dd></div>
        </dl>
        <ol className="transport-legs">{option.legs.map(leg => <li key={leg}>{leg}</li>)}</ol>
        {option.published?.length > 0 && <p className="cost-published">Published {option.published.map(item => item.text).join(' + ')}</p>}
        <p className="cost-basis">{option.basis}</p>
        <p className="cost-source"><a href={option.source.url} target="_blank" rel="noreferrer">{option.source.publisher}</a> <span className="src-date">read {option.source.retrieved_at}</span></p>
      </article>)}
    </div>
  </section>;
}

function StaysPanel({plan}) {
  const stays = plan.sections.stays;
  return <section className="budget-block">
    <div className="block-head">
      <h3>Where the room money goes</h3>
      <p className="help-copy">{stays.note}</p>
    </div>
    <ul className="stay-panel">
      {stays.options.map(stay => <li key={stay.id}>
        {stay.image && <figure className="stay-photo">
          <Picture image={stay.image} className="stay-image" sizes="(max-width:659px) 92vw, 320px"/>
          <figcaption><span className="photo-label">{stay.image.label}</span><Credit image={stay.image}/></figcaption>
        </figure>}
        <div>
          <strong>{stay.label}</strong>
          <dl className="mode-figures">
            <div><dt>Per room, per night</dt><dd>{span(stay.per_room_night_low_paise, stay.per_room_night_high_paise)}</dd></div>
            <div><dt>{stay.rooms} room{stay.rooms === 1 ? '' : 's'} for {stay.nights} night{stay.nights === 1 ? '' : 's'}</dt><dd>{span(stay.total_low_paise, stay.total_high_paise)}</dd></div>
          </dl>
          {stay.published?.length > 0 && <p className="cost-published">Published {stay.published.map(item => item.text).join(' + ')}</p>}
          <p className="cost-basis">{stay.basis}</p>
          <p className="cost-source"><a href={stay.source.url} target="_blank" rel="noreferrer">{stay.source.publisher}</a> <span className="src-date">read {stay.source.retrieved_at}</span></p>
        </div>
      </li>)}
    </ul>
    <ProviderGap title="Property photographs, live rates and availability" provider={stays.provider}/>
  </section>;
}

function FoodPanel({plan}) {
  const food = plan.sections.food;
  return <section className="budget-block">
    <div className="block-head">
      <h3>Food and getting around town</h3>
      <p className="help-copy">Daily bands as published, multiplied by the party and the days. Restaurant names, menus and prices need a places provider key.</p>
    </div>
    <div className="food-panel">
      {food.image && <figure className="food-photo">
        <Picture image={food.image} className="food-image" sizes="(max-width:659px) 92vw, 320px"/>
        <figcaption><span className="photo-label">{food.image.label}</span><Credit image={food.image}/></figcaption>
      </figure>}
      <div>
        <dl className="mode-figures">
          <div><dt>Per person, per day</dt><dd>{span(food.per_person_day_low_paise, food.per_person_day_high_paise)}</dd></div>
          <div><dt>{plan.travellers} travellers, {plan.days} days</dt><dd>{span(food.total_low_paise, food.total_high_paise)}</dd></div>
          {food.local_transport && <div><dt>Local travel, per person, per day</dt><dd>{span(food.local_transport.per_person_day_low_paise, food.local_transport.per_person_day_high_paise)}</dd></div>}
        </dl>
        {food.published?.length > 0 && <p className="cost-published">Published {food.published.map(item => item.text).join(' + ')}</p>}
        <p className="cost-basis">{food.basis}</p>
        <p className="cost-source"><a href={food.source.url} target="_blank" rel="noreferrer">{food.source.publisher}</a> <span className="src-date">read {food.source.retrieved_at}</span></p>
        {food.local_transport && <>
          <p className="cost-basis">{food.local_transport.basis}</p>
          <p className="cost-source"><a href={food.local_transport.source.url} target="_blank" rel="noreferrer">{food.local_transport.source.publisher}</a> <span className="src-date">read {food.local_transport.source.retrieved_at}</span></p>
        </>}
      </div>
    </div>
    <div className="provider-gap" data-status="provider_not_configured">
      <p className="eyebrow"><i/> NOT CONNECTED</p>
      <strong>Restaurants, menus and dish prices</strong>
      <p>Named restaurants with menus, opening hours and current dish prices need a places provider key. Until one is connected this tab shows the published daily band and a photograph of the regional dish, not a restaurant plate.</p>
      <p className="cost-basis">Would contain: named places, menu prices, opening hours, ratings. Needs GOOGLE_PLACES_API_KEY.</p>
    </div>
  </section>;
}

function AttractionsPanel({plan}) {
  const attractions = plan.sections.attractions;
  return <section className="budget-block">
    <div className="block-head">
      <h3>What to see, and what it costs</h3>
      <p className="help-copy">{attractions.note}</p>
    </div>
    <ul className="sight-list">
      {attractions.items.map(item => <li key={item.id}>
        {item.image && <figure className="sight-photo">
          <Picture image={item.image} className="sight-image" sizes="160px"/>
          <figcaption><Credit image={item.image}/></figcaption>
        </figure>}
        <div>
          <strong>{item.label}</strong>
          <span className="status-chip" data-status={item.free ? 'official_published' : item.status}>{item.free ? 'Free' : STATUS[item.status]}</span>
          <dl className="mode-figures">
            <div><dt>Per person</dt><dd>{item.free ? 'Free' : span(item.fee_per_person_low_paise, item.fee_per_person_high_paise)}</dd></div>
            <div><dt>For {plan.travellers}</dt><dd>{item.free ? 'Free' : span(item.total_low_paise, item.total_high_paise)}</dd></div>
          </dl>
          {item.published?.length > 0 && <p className="cost-published">Published {item.published.map(entry => entry.text).join(' + ')}</p>}
          <p className="cost-basis">{item.basis}</p>
          <p className="cost-source"><a href={item.source.url} target="_blank" rel="noreferrer">{item.source.publisher}</a> <span className="src-date">read {item.source.retrieved_at}</span></p>
        </div>
      </li>)}
    </ul>
  </section>;
}

function ItineraryPanel({plan}) {
  const itinerary = plan.sections.itinerary;
  return <section className="budget-block">
    <div className="block-head">
      <h3>Day by day</h3>
      <p className="help-copy">{itinerary.note}</p>
    </div>
    <ol className="day-list">
      {itinerary.days.map(day => <li key={day.day}>
        <h4>Day {day.day}<span className="day-cost">{span(day.cost.total_low_paise, day.cost.total_high_paise)} on this day</span></h4>
        <p className="day-kind">{day.kind === 'travel' ? `Travel day · ${day.travel_hours} hours of the journey as documented` : 'A day without a journey'}</p>
        <ul>{day.items.map(item => <li key={item.title} data-kind={item.kind}>
          <strong>{item.title}</strong><span className="cost-basis">{item.detail}</span>
          {item.hours_status === 'published' && <p className="day-hours">Open {item.hours}, as listed by <a href={item.hours_source?.url} target="_blank" rel="noreferrer">{item.hours_source?.publisher}</a> on {item.hours_source?.retrieved_at}.</p>}
          {item.hours_status !== 'published' && item.hours_note && <p className="day-hours day-gap">{item.hours_note}</p>}
          {item.alternatives?.length > 0 && <ul className="day-alts">
            {item.alternatives.map(option => <li key={option.label}>{option.label} · {span(option.per_person_one_way_low_paise, option.per_person_one_way_high_paise)} per person one way · {option.duration_hours} hours</li>)}
          </ul>}
          {item.alternatives_note && <p className="day-hours">{item.alternatives_note}</p>}
        </li>)}</ul>
        {day.travel_note && <p className="day-hours">{day.travel_note}</p>}
        <p className="day-cost-note">{span(day.cost.subtotal_low_paise, day.cost.subtotal_high_paise)} of documented costs plus {plan.contingency_percent} per cent contingency {span(day.cost.contingency_low_paise, day.cost.contingency_high_paise)}: {span(day.cost.total_low_paise, day.cost.total_high_paise)}</p>
      </li>)}
    </ol>
    {itinerary.not_fitting?.length > 0 && <div className="day-overflow">
      <h4>Not in this trip</h4>
      <ul>{itinerary.not_fitting.map(item => <li key={item.title}>
        <strong>{item.title}</strong> <span className="status-chip" data-status={item.hours_status === 'published' ? 'official_published' : 'indicative'}>{item.hours_status === 'published' ? `Open ${item.hours}` : 'Hours not published'}</span>
        <p className="cost-basis">{item.reason}</p>
      </li>)}</ul>
      <p className="cost-basis">{itinerary.not_fitting_note}</p>
      {itinerary.extra_day && <p className="cost-basis">A {itinerary.extra_day.days}-day trip prices at {span(itinerary.extra_day.floor_paise, itinerary.extra_day.expected_paise)} for this party, {span(itinerary.extra_day.added_floor_paise, itinerary.extra_day.added_expected_paise)} more than this one.</p>}
    </div>}
    <p className="cost-basis">{itinerary.cost_note}</p>
  </section>;
}

/** Re-read a cited page: shows what it says now beside the record, and changes nothing. */
function Recheck({url}) {
  const [state,setState]=useState({status:'idle'});
  async function run() {
    setState({status:'loading'});
    try { setState({status:'done',data:await recheckSource(url)}); }
    catch (error) { setState({status:'error',message:error.message}); }
  }
  return <div className="recheck">
    <button className="button subtle" type="button" onClick={run} disabled={state.status==='loading'}>
      {state.status==='loading'?'Reading the page…':'Re-read this page'}
    </button>
    {state.status==='error'&&<p className="field-error" role="alert">{state.message}</p>}
    {state.status==='done'&&<div className="recheck-result" role="status">
      {state.data.status!=='ok'
        ? <p>{state.data.reason || 'The page could not be read.'}</p>
        : <>
          <p className="cost-basis">Read now. Nothing here changes the record.</p>
          <ul>{state.data.figures.map(figure=><li key={`${figure.label}-${figure.text}`}>
            <strong>{figure.text}</strong>{' '}
            {figure.present
              ? 'is still on the page'
              : <>is no longer on the page{ figure.nearby_numbers.length ? <>; numbers near “{figure.label}” now: {figure.nearby_numbers.join(', ')}</> : null}</>}
          </li>)}</ul>
          <p className="cost-basis">{state.data.note}</p>
        </>}
    </div>}
  </div>;
}

/** The printable plan. Text only: a printed page carries the numbers and their sources, not photographs. */
function PrintPlan({plan}) {
  const itinerary=plan.sections.itinerary;
  return <>
    <section className="budget-block"><h3>Day by day</h3>
      <ol className="print-days">
        {itinerary.days.map(day => <li className="print-day" key={day.day}>
          <h4>Day {day.day} · {span(day.cost.total_low_paise, day.cost.total_high_paise)}</h4>
          <p className="cost-basis">{day.kind === 'travel' ? `Travel day: ${day.travel_hours} hours of the journey as documented.` : 'A day without a journey.'} {span(day.cost.subtotal_low_paise, day.cost.subtotal_high_paise)} of documented costs plus {plan.contingency_percent} per cent contingency {span(day.cost.contingency_low_paise, day.cost.contingency_high_paise)}.</p>
          <ul>{day.items.map(item => <li key={item.title}><strong>{item.title}</strong> <span className="cost-basis">{item.detail}</span>
            {item.hours_status === 'published' && <span className="cost-basis"> Open {item.hours}, as listed by {item.hours_source?.publisher} on {item.hours_source?.retrieved_at}.</span>}
            {item.hours_status !== 'published' && item.hours_note && <span className="cost-basis"> {item.hours_note}</span>}
            {item.alternatives?.map(option => <span className="cost-basis" key={option.label}> Also documented: {option.label}, {span(option.per_person_one_way_low_paise, option.per_person_one_way_high_paise)} per person one way, {option.duration_hours} hours.</span>)}
          </li>)}</ul>
        </li>)}
      </ol>
      {itinerary.not_fitting?.length > 0 && <>
        <h3>Not in this trip</h3>
        <ul>{itinerary.not_fitting.map(item => <li key={item.title}><strong>{item.title}</strong> <span className="cost-basis">{item.reason}</span></li>)}</ul>
        <p className="cost-basis">{itinerary.not_fitting_note}{itinerary.extra_day ? ` A ${itinerary.extra_day.days}-day trip prices at ${span(itinerary.extra_day.floor_paise, itinerary.extra_day.expected_paise)} for this party, ${span(itinerary.extra_day.added_floor_paise, itinerary.extra_day.added_expected_paise)} more than this one.` : ''}</p>
      </>}
    </section>
    <section className="budget-block"><h3>Cost breakdown</h3>
      <ol className="print-costs">
        {plan.lines.map(line => <li className="print-cost" key={`${line.category}-${line.label}`}>
          <p className="cost-name">{line.label} <span className="status-chip" data-status={line.status}>{STATUS[line.status]}</span></p>
          <p className="cost-range">{span(line.amount_low_paise,line.amount_high_paise)}{line.published?.length>0?` · published ${line.published.map(item=>item.text).join(' + ')}`:''}</p>
          <p className="cost-basis">{line.basis}</p>
          <p className="cost-source">{line.source.publisher} · read {line.source.retrieved_at}</p>
          {line.verification && !['unchanged','not_checked'].includes(line.verification.status) && <p className="verify-flag" data-status={line.verification.status}>{line.verification.label}</p>}
        </li>)}
        <li className="print-cost total-row">
          <p className="cost-name">Contingency and total <span className="status-chip" data-status="indicative">Calculated</span></p>
          <p className="cost-range">{span(plan.totals.floor_paise,plan.totals.expected_paise)} · {plan.contingency_percent} per cent contingency, not a quote</p>
        </li>
      </ol>
    </section>
  </>;
}

/** Saving is an account action, so the control says what it needs first. */
function SaveTrip({plan, budgetTotal}) {
  const [account,setAccount]=useState({status:'loading'});
  const [state,setState]=useState({status:'idle'});
  useEffect(()=>{
    let live=true;
    accountMe().then(me=>{if(live)setAccount(me);}).catch(()=>{if(live)setAccount({status:'unreachable'});});
    return ()=>{live=false;};
  },[]);
  if(account.status==='loading')return null;
  if(account.status==='unavailable'||account.status==='unreachable')
    return <p className="trip-save-note">{account.message||'Accounts are not switched on, so this trip cannot be saved to an account.'}</p>;
  if(account.status==='signed_out')
    return <p className="trip-save-note">Trips are saved to an account. <a href="#account">Sign in</a> to keep this one.</p>;
  async function save() {
    setState({status:'saving'});
    const payload={
      origin:plan.origin?.id||'bengaluru',
      destination:plan.destination.id,
      destination_label:plan.destination.name,
      amount:Math.round((budgetTotal||0)/100),
      amount_paise:budgetTotal||0,
      scope:'total',
      travellers:plan.travellers,
      days:plan.days,
      state:plan.feasibility.state,
      state_label:plan.feasibility.label,
      floor_paise:plan.totals.floor_paise,
      expected_paise:plan.totals.expected_paise,
      saved_at:new Date().toISOString(),
    };
    try {
      const result=await saveTrip(`${plan.origin?.name?`${plan.origin.name} to `:''}${plan.destination.name}`, payload);
      if(result.status==='success')setState({status:'saved',id:result.trip.id});
      else setState({status:'error',message:result.message||'That trip could not be saved.'});
    } catch { setState({status:'error',message:'The account service could not be reached.'}); }
  }
  return <div className="trip-save">
    <button className="button subtle" type="button" onClick={save} disabled={state.status==='saving'||state.status==='saved'}>{state.status==='saving'?'Saving…':state.status==='saved'?'Saved to your account':'Save this trip'}</button>
    {state.status==='saved'&&<a className="trip-save-note" href="#itinerary">Open My itinerary</a>}
    {state.status==='error'&&<span className="field-error" role="alert">{state.message}</span>}
  </div>;
}

/** A trip that can leave this browser: the link carries the request and the engine re-prices it. */
function ShareTrip({plan, budgetTotal}) {
  const [state,setState]=useState({status:'idle'});
  let link='';
  try {
    const params=new URLSearchParams({
      d:plan.destination.id,
      b:String(Math.round((budgetTotal||0)/100)),
      t:String(plan.travellers),
      n:String(plan.days),
      o:plan.origin?.id||'bengaluru',
      s:plan.budget?.scope||'total',
    });
    link=`${window.location.origin}${window.location.pathname}#budget?${params.toString()}`;
  } catch { link=''; }
  async function copy() {
    try { await navigator.clipboard.writeText(link); setState({status:'copied'}); }
    catch { setState({status:'manual'}); }
  }
  return <div className="trip-share">
    <button className="button subtle" type="button" onClick={copy}>Share this trip</button>
    <button className="button subtle" type="button" onClick={()=>window.print()}>Print or save as PDF</button>
    {state.status!=='idle'&&<input className="share-link" readOnly value={link} aria-label="Shareable trip link" onFocus={event=>event.target.select()}/>}
    {state.status==='copied'&&<span className="trip-save-note" role="status">Link copied. It opens this plan on any device.</span>}
    {state.status==='manual'&&<span className="trip-save-note" role="status">Copy the link above.</span>}
  </div>;
}

function TripDashboard({data, plan, budgetTotal}) {
  const [tab, setTab] = useState('overview');
  const active = TABS.find(entry => entry[0] === tab);
  return <div className="trip-dash">
    <div className="budget-pin-wrap">
      <div className="budget-pin" role="status">
        <span>{plan.feasibility.label} · {plan.destination.name}</span>
        <b>{span(plan.totals.floor_paise, plan.totals.expected_paise)} <span className="pin-vs">against {money(budgetTotal)}</span></b>
      </div>
    </div>
    <div className="trip-tabs" role="tablist" aria-label="Trip sections">
      {TABS.map(([id, label]) => <button key={id} type="button" role="tab" id={`tab-${id}`} aria-selected={tab === id} aria-controls={`panel-${id}`} className="trip-tab" data-active={tab === id} onClick={() => setTab(id)}>{label}</button>)}
    </div>
    <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`} className="trip-panel" tabIndex={0}>
      <h2 className="sr-only">{active ? active[1] : ''}</h2>
      <SaveTrip plan={plan} budgetTotal={budgetTotal}/>
      <ShareTrip plan={plan} budgetTotal={budgetTotal}/>
      {tab === 'overview' && <OverviewPanel data={data} plan={plan}/>}
      {tab === 'transport' && <TransportPanel plan={plan}/>}
      {tab === 'stays' && <StaysPanel plan={plan}/>}
      {tab === 'food' && <FoodPanel plan={plan}/>}
      {tab === 'attractions' && <AttractionsPanel plan={plan}/>}
      {tab === 'itinerary' && <ItineraryPanel plan={plan}/>}
      {tab === 'budget' && <CostLines plan={plan}/>}
      {tab === 'map' && <TripMap plan={plan}/>}
    </div>
    <div className="print-plan">
      <h1>{plan.destination.name} · {plan.days} days · {plan.travellers} travellers</h1>
      <p className="print-verdict">{plan.feasibility.label} · {span(plan.totals.floor_paise, plan.totals.expected_paise)} against {money(budgetTotal)}</p>
      <PrintPlan plan={plan}/>
      <section className="budget-block"><h3>Where these numbers come from</h3>
        <ul className="source-list">{data.sources.map(source => <li key={source.url}><a href={source.url}>{source.publisher}</a><span className="cost-basis"> read {source.retrieved_at} · <span className="status-chip" data-status={source.status}>{STATUS[source.status]}</span></span></li>)}</ul>
        <ul className="note-list">{data.data_notes.map(note => <li key={note}>{note}</li>)}</ul>
      </section>
      <p className="cost-basis">Shared from StaySense. Every figure is a dated public listing or a published tariff, read on the date shown; nothing here is a live fare or a booking.</p>
    </div>
    <section className="budget-block" aria-labelledby="notes-heading">
      <h3 id="notes-heading">Where these numbers come from</h3>
      <ul className="source-list">{data.sources.map(source => <li key={source.url}><a href={source.url} target="_blank" rel="noreferrer">{source.publisher}</a><span className="cost-basis"> read {source.retrieved_at} · <span className="status-chip" data-status={source.status}>{STATUS[source.status]}</span></span></li>)}</ul>
      <ul className="note-list">{data.data_notes.map(note => <li key={note}>{note}</li>)}</ul>
    </section>
  </div>;
}

const EXAMPLES = [
  { id: 'manali', title: 'Bengaluru to Manali', line: '₹5,000, 2 travellers, 3 days', preset: { destination: 'manali', amount: '5000', travellers: '2', days: '3', scope: 'total' } },
  { id: 'mysore', title: 'Bengaluru to Mysuru', line: '₹12,000, 2 travellers, 3 days', preset: { destination: 'mysore', amount: '12000', travellers: '2', days: '3', scope: 'total' } },
  { id: 'hampi', title: 'Bengaluru to Hampi', line: '₹9,000, 2 travellers, 3 days', preset: { destination: 'hampi', amount: '9000', travellers: '2', days: '3', scope: 'total' } },
];

function Home({places, onExample, onPick}) {
  const priced = places.filter(place => place.starting_price?.priced);
  const [world,setWorld]=useState([]);
  useEffect(()=>{
    const controller=new AbortController();
    featuredDestinations(controller.signal).then(data=>setWorld(data.cards)).catch(()=>setWorld([]));
    return ()=>controller.abort();
  },[]);
  return <div className="home">
    <section className="home-cards-block" aria-labelledby="home-destinations">
      <div className="block-head">
        <h2 id="home-destinations">Destinations in the dataset</h2>
        <p className="help-copy">A starting price is the cheapest documented plan for two travellers over three days, contingency included, from a dated public listing, not a live fare. A destination the dataset cannot fully price says what it is missing instead.</p>
      </div>
      <ul className="home-cards">
        {places.map(place => <li key={place.id}>
          <button type="button" className="home-card" onClick={() => onExample({ destination: place.id })}>
            {place.image ? <Picture image={place.image} className="home-card-image" sizes="(max-width:659px) 92vw, 280px"/> : <span className="home-card-empty" aria-hidden="true"><Icon name="compass" size={26}/></span>}
            <strong>{place.name}</strong>
            <span className="home-region">{place.region}</span>
            {place.starting_price?.priced
              ? <span className="home-from">from {money(place.starting_price.floor_paise)}<small> for {place.starting_price.travellers} travellers, {place.starting_price.days} days</small></span>
              : <span className="home-from">Not priced yet<small> {place.starting_price?.reason}</small></span>}
          </button>
          <CardCredit image={place.image}/>
        </li>)}
      </ul>
    </section>

    {world.length>0&&<section className="home-cards-block" aria-labelledby="home-world">
      <div className="block-head">
        <h2 id="home-world">Anywhere else</h2>
        <p className="help-copy">Places with no city cost record. A country estimate is the published price index for that country, indexed to India, and it is labelled as an estimate everywhere it appears. It is never shown as a city fare, and travel to the country is not included.</p>
      </div>
      <ul className="home-cards">
        {world.filter(card=>card.evidence_tier!==1).map(card=><li key={card.id}>
          <button type="button" className="home-card" onClick={()=>onPick(card)}>
            {card.image
              ? <Picture image={card.image} className="home-card-image" sizes="(max-width:659px) 42vw, 280px"/>
              : <span className="home-card-empty" aria-hidden="true"><Icon name="compass" size={26}/></span>}
            <strong>{card.name}</strong>
            <span className="home-region">{card.country}</span>
            <span className="chip" data-tone="warn">{card.evidence_label}</span>
            <span className="home-from">{card.country_price_index}× India<small> country price index, not a city fare</small></span>
          </button>
          <CardCredit image={card.image}/>
        </li>)}
      </ul>
    </section>}

    <section className="home-examples" aria-labelledby="home-examples-heading">
      <h2 id="home-examples-heading">Three trips to open</h2>
      <ul>{EXAMPLES.map(example => <li key={example.id}>
        <button type="button" className="example-card" onClick={() => onExample(example.preset)}>
          <strong>{example.title}</strong>
          <span>{example.line}</span>
          <span className="example-go">Open<Icon name="arrow" size={16}/></span>
        </button>
      </li>)}</ul>
    </section>

    <section className="home-how" aria-labelledby="home-how-heading">
      <h2 id="home-how-heading">How the numbers are tiered</h2>
      <ol>
        <li><strong>Tier 1, city sources.</strong> What you are looking at: a dated page for this city, cited row by row with the date it was read. {priced.length} of {places.length} destinations here have it.</li>
        <li><strong>Tier 2, country estimates.</strong> Where no city source exists, a country-level published index can stand in, and it is labelled as a country estimate everywhere it appears. No country average is shown as a city fare.</li>
        <li><strong>Tier 3, provider prices.</strong> A connected provider would supply live fares and rooms, and those would supersede both tiers and be marked as live. No provider is connected yet.</li>
      </ol>
    </section>
  </div>;
}

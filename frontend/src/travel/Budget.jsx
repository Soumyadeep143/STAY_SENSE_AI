import {lazy,Suspense,useEffect,useRef,useState} from 'react';
import {CatalogRateLimit,planBudget,planDestinations} from './client';
import {Retry} from './Retry';
import {Icon} from './icons';
const BudgetMap=lazy(()=>import('./BudgetMap'));

const money = paise => `₹${new Intl.NumberFormat('en-IN',{maximumFractionDigits:2}).format(paise/100)}`;
const span = (low,high) => low===high ? money(low) : `${money(low)} – ${money(high)}`;
const STATUS = {official_published:'Published tariff',third_party_listed:'Dated listing',indicative:'Estimate'};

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
          </div>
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

export default function Budget() {
  const [form,setForm]=useState({origin:'bengaluru',destination:'manali',amount:'5000',scope:'total',travellers:'2',days:'3'});
  const [places,setPlaces]=useState([]);
  const [result,setResult]=useState(/** @type {{status:string,data?:any,message?:string,retryAt?:number}} */ ({status:'idle'}));
  const [attempt,setAttempt]=useState(0);
  const heading=useRef(null);

  useEffect(()=>{
    const controller=new AbortController();
    planDestinations(controller.signal).then(r=>setPlaces(r.destinations)).catch(()=>setPlaces([]));
    return ()=>controller.abort();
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
  const plan=result.data?.plan;
  const budgetTotal=result.data?.request?.budget?.total_paise;

  return <section className="workspace layout budget-planner" aria-labelledby="budget-heading">
    <header className="workspace-top">
      <p className="eyebrow"><i/> BUDGET-FIRST PLANNING</p>
      <h1 id="budget-heading" tabIndex={-1}>Can you actually afford this trip?</h1>
      <p>Give a budget and a destination. The engine adds up transport, stay, food, local travel and entry fees from dated public sources, says whether the trip fits, and shows the gap when it does not.</p>
    </header>

    <div className="budget-grid">
      <form className="budget-form" onSubmit={submit}>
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
        {result.status==='idle' && <div className="empty-box"><h3>Start with a budget</h3><p>The default is the trip people ask about most: Bengaluru to Manali, ₹5,000, two travellers, three days. Run it and see the honest answer.</p></div>}
        {result.status==='loading' && <div className="empty-box" role="status"><p>Adding up transport, stay, food and entry fees…</p><div className="skeleton"/><div className="skeleton"/></div>}
        {result.status==='error' && <div className="empty-box" role="alert"><h3>The budget engine did not answer</h3><p>{result.message}</p><Retry primary at={result.retryAt} onRetry={()=>setAttempt(attempt+1)} label="Try again"/></div>}
        {result.status==='done' && result.data?.status==='incomplete_data' && <div className="empty-box"><h3>Not enough data to price this</h3><p>{result.data.message}</p><Alternatives rows={result.data.alternatives} budgetTotal={budgetTotal}/></div>}
        {result.status==='done' && plan && <>
          <div className="budget-pin-wrap">
            <div className="budget-pin" role="status">
              <span>{plan.feasibility.label} · {plan.destination.name}</span>
              <b>{span(plan.totals.floor_paise,plan.totals.expected_paise)} <span className="pin-vs">against {money(budgetTotal)}</span></b>
            </div>
          </div>
          <Verdict plan={plan} budgetTotal={budgetTotal}/>
          <DurationWarning plan={plan}/>
          <CostLines plan={plan}/>
          <TripMap plan={plan}/>
          <Transport plan={plan}/>
          <Adjustments adjustments={result.data.adjustments}/>
          <Alternatives rows={result.data.alternatives} budgetTotal={budgetTotal}/>
          <Providers providers={result.data.providers}/>
          <section className="budget-block" aria-labelledby="notes-heading">
            <h3 id="notes-heading">Where these numbers come from</h3>
            <ul className="source-list">{result.data.sources.map(source=><li key={source.url}><a href={source.url} target="_blank" rel="noreferrer">{source.publisher}</a><span className="cost-basis"> read {source.retrieved_at} · <span className="status-chip" data-status={source.status}>{STATUS[source.status]}</span></span></li>)}</ul>
            <ul className="note-list">{result.data.data_notes.map(note=><li key={note}>{note}</li>)}</ul>
          </section>
        </>}
        {result.status==='done' && !plan && result.data?.status==='ok' && <Alternatives rows={result.data.alternatives} budgetTotal={budgetTotal}/>}
      </div>
    </div>
  </section>;
}

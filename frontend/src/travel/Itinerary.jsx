import {useEffect,useState} from 'react';
import {Icon} from './icons';
import {price} from './places';

/** Saved trips carry paise; show rupees, never the sample catalog's dollars. */
const rupees = paise => `\u20b9${Math.round((Number(paise)||0)/100).toLocaleString('en-IN')}`;
import {accountMe,deleteTrip,savedTrips} from './client';

/** Hand a saved trip back to the planner without inventing a second code path. */
function reopen(payload) {
  try {
    sessionStorage.setItem('staysense:reopen', JSON.stringify({
      origin: payload.origin || 'bengaluru',
      destination: payload.destination,
      amount: payload.amount,
      scope: payload.scope || 'total',
      travellers: payload.travellers,
      days: payload.days,
    }));
  } catch { /* the planner still opens, just without the trip filled in */ }
  window.location.hash = '#budget';
}

export default function Itinerary({items,onChange,onExplore}) {
  const [day,setDay]=useState('1');
  const [label,setLabel]=useState('');
  const [account,setAccount]=useState({status:'loading'});
  const [trips,setTrips]=useState(null);
  const days=[...new Set([...items.map(i=>i.day),1])].sort((a,b)=>a-b);

  useEffect(()=>{
    let live=true;
    accountMe().then(me=>{if(live)setAccount(me);}).catch(()=>{if(live)setAccount({status:'unreachable'});});
    return ()=>{live=false;};
  },[]);

  useEffect(()=>{
    if(account.status!=='signed_in'){setTrips(null);return;}
    let live=true;
    savedTrips().then(result=>{if(live)setTrips(Array.isArray(result.trips)?result.trips:[]);}).catch(()=>{if(live)setTrips([]);});
    return ()=>{live=false;};
  },[account.status]);

  function add(event) {
    event.preventDefault();
    if(!label.trim())return;
    onChange([...items,{id:crypto.randomUUID(),day:Number(day),label:label.trim()}], 'Stop added to your trip.');
    setLabel('');
  }
  function move(row,direction) {
    const at=items.findIndex(x=>x.id===row.id);
    let other=at+direction;
    while(items[other] && items[other].day!==row.day) other+=direction;
    if(!items[other])return;
    const next=[...items]; [next[at],next[other]]=[next[other],next[at]];onChange(next,'Stop moved.');
  }
  return <section className="workspace layout itinerary" aria-labelledby="itinerary-heading">
    <header className="workspace-top"><p className="eyebrow"><i/> YOUR PLANNING SPACE</p><h1 id="itinerary-heading" tabIndex={-1}>My itinerary</h1>
      <p>{account.status==='signed_in'?'Trips you save from the budget planner are kept in your account. The day plan below is saved in this browser.':'Sketch out the days and keep the stays you want to compare. Your trip is saved only in this browser until you sign in.'}</p></header>

    <section className="budget-block" aria-labelledby="saved-trips-heading">
      <div className="block-head"><h2 id="saved-trips-heading">Saved to your account</h2>
        <p className="help-copy">{account.status==='signed_in'?'Every trip you saved from the planner, newest first.':'Sign in to keep trips in your account instead of one browser.'}</p></div>
      {account.status==='loading' && <p className="cost-basis" role="status">Checking your account…</p>}
      {(account.status==='signed_out'||account.status==='unreachable') && <p><a className="button subtle" href="#account">Sign in or create an account</a></p>}
      {account.status==='unavailable' && <p className="cost-basis">{account.message||'Accounts are not switched on for this deployment.'}</p>}
      {account.status==='signed_in' && (trips===null ? <p className="cost-basis" role="status">Loading your trips…</p>
        : trips.length===0 ? <p className="cost-basis">No trips saved yet. Price one on the budget planner and save it there.</p>
        : <ul className="saved-trips">{trips.map(trip=><li key={trip.id}>
            <div>
              <h3>{trip.title}</h3>
              <p className="cost-basis">{trip.payload?.destination_label||trip.payload?.destination} · {trip.payload?.travellers} travellers, {trip.payload?.days} days · saved {String(trip.updated_at||'').slice(0,10)}</p>
              {trip.payload?.state&&<p className="cost-basis">{trip.payload.state_label||trip.payload.state} · {rupees(trip.payload?.floor_paise)} to {rupees(trip.payload?.expected_paise)} against {rupees(trip.payload?.amount_paise)}</p>}
            </div>
            <div className="row-actions">
              <button className="button subtle" type="button" onClick={()=>reopen(trip.payload||{})}>Open in the planner</button>
              <button className="icon-button" type="button" aria-label={`Delete ${trip.title}`} title="Delete saved trip" onClick={async()=>{try{await deleteTrip(trip.id);}catch{/* re-read on the next visit */}setTrips(rows=>rows.filter(row=>row.id!==trip.id));}}><Icon name="close" size={17}/></button>
            </div>
          </li>)}</ul>)}
    </section>

    <div className="workspace-grid"><aside className="workspace-sidebar"><form onSubmit={add} className="itinerary-form"><h2>Add a stop</h2><label>Day<input type="number" min={1} max={30} value={day} onChange={e=>setDay(e.target.value)} required/></label><label>Stop name<input type="text" value={label} onChange={e=>setLabel(e.target.value)} required maxLength={100} placeholder="e.g. Morning at Wat Arun"/></label><button className="button primary" type="submit"><Icon name="add" size={18}/> Add to itinerary</button><button className="button subtle" type="button" onClick={onExplore}>Explore destinations</button></form></aside>
      <div className="timeline" aria-label="Itinerary timeline">{days.map(dayNumber=>{const rows=items.filter(i=>i.day===dayNumber);return <section className="day" key={dayNumber}><div className="day-mark"><Icon name="calendar" size={20}/></div><div className="day-body"><h2>Day {dayNumber}</h2>{!rows.length?<p>No stops yet. Add a stop or save a stay from the catalog.</p>:<ol>{rows.map((row,index)=><li key={row.id}><div><h3>{row.label}</h3>{row.stay && <><p>{row.stay.area || row.stay.city} · {row.stay.city}</p><p>{price(row.stay.price_usd)} in the sample catalog · Not bookable here</p></>}</div><div className="row-actions"><button className="icon-button" aria-label={`Move ${row.label} earlier`} title="Move earlier" disabled={index===0} onClick={()=>move(row,-1)}><Icon name="up" size={17}/></button><button className="icon-button" aria-label={`Move ${row.label} later`} title="Move later" disabled={index===rows.length-1} onClick={()=>move(row,1)}><Icon name="down" size={17}/></button><button className="icon-button" aria-label={`Remove ${row.label}`} title="Remove stop" onClick={()=>onChange(items.filter(i=>i.id!==row.id),'Stop removed.')}><Icon name="close" size={17}/></button></div></li>)}</ol>}</div></section>})}</div>
    </div>
  </section>;
}

import {useState} from 'react';
import {Icon} from './icons';
import {price,stayKey} from './places';

export default function Itinerary({items,onChange,onExplore}) {
  const [day,setDay]=useState(1);
  const [label,setLabel]=useState('');
  const days=[...new Set([...items.map(i=>i.day),1])].sort((a,b)=>a-b);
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
    <header className="workspace-top"><p className="eyebrow"><i/> YOUR PLANNING SPACE</p><h1 id="itinerary-heading" tabIndex="-1">My itinerary</h1><p>Sketch out the days and keep the stays you want to compare. Your trip is saved only in this browser.</p></header>
    <div className="workspace-grid"><aside className="workspace-sidebar"><form onSubmit={add} className="itinerary-form"><h2>Add a stop</h2><label>Day<input type="number" min="1" max="30" value={day} onChange={e=>setDay(e.target.value)} required/></label><label>Stop name<input type="text" value={label} onChange={e=>setLabel(e.target.value)} required maxLength={100} placeholder="e.g. Morning at Wat Arun"/></label><button className="button primary" type="submit"><Icon name="add" size={18}/> Add to itinerary</button><button className="button subtle" type="button" onClick={onExplore}>Explore destinations</button></form></aside>
      <div className="timeline" aria-label="Itinerary timeline">{days.map(dayNumber=>{const rows=items.filter(i=>i.day===dayNumber);return <section className="day" key={dayNumber}><div className="day-mark"><Icon name="calendar" size={20}/></div><div className="day-body"><h2>Day {dayNumber}</h2>{!rows.length?<p>No stops yet. Add a stop or save a stay from the catalog.</p>:<ol>{rows.map((row,index)=><li key={row.id}><div><h3>{row.label}</h3>{row.stay && <><p>{row.stay.area || row.stay.city} · {row.stay.city}</p><p>{price(row.stay.price_usd)} in the demo catalog</p></>}</div><div className="row-actions"><button className="icon-button" aria-label={`Move ${row.label} earlier`} title="Move earlier" disabled={index===0} onClick={()=>move(row,-1)}><Icon name="up" size={17}/></button><button className="icon-button" aria-label={`Move ${row.label} later`} title="Move later" disabled={index===rows.length-1} onClick={()=>move(row,1)}><Icon name="down" size={17}/></button><button className="icon-button" aria-label={`Remove ${row.label}`} title="Remove stop" onClick={()=>onChange(items.filter(i=>i.id!==row.id),'Stop removed.')}><Icon name="close" size={17}/></button></div></li>)}</ol>}</div></section>})}</div>
    </div>
  </section>;
}

export function itemForStay(stay) {return {id:stayKey(stay),day:1,label:stay.hotel_name,stay:{hotel_name:stay.hotel_name, area:stay.area, city:stay.city, country:stay.country, price_usd:stay.price_usd}};}

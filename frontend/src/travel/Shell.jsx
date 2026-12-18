import {Component,lazy,Suspense,useEffect,useState} from 'react';
import Catalog from './Catalog';
import Explore from './Explore';
import {Icon} from './icons';
import {featured,stayKey} from './places';
const Planner=lazy(()=>import('./Planner'));
const Budget=lazy(()=>import('./Budget'));
const Workspace=lazy(()=>import('./Workspace'));
const Itinerary=lazy(()=>import('./Itinerary'));
const Account=lazy(()=>import('./Account'));

/** @returns {[any[], (value: any[]) => boolean]} */
function useStored(key) {
  const [items,setItems]=useState(()=>{try{const value=JSON.parse(localStorage.getItem(key) || '[]');return Array.isArray(value)?value.filter(x=>x&&typeof x==='object'):[];}catch{return [];}});
  const save = (value)=>{setItems(value);try{localStorage.setItem(key,JSON.stringify(value));return true;}catch{return false;}};
  return [items,save];
}
class PanelBoundary extends Component {
  state={broken:false};
  static getDerivedStateFromError(){return {broken:true};}
  render(){return this.state.broken ? <div className="layout empty-box" role="alert"><h1>This view couldn’t load</h1><p>Try again without losing the trip saved in this browser.</p><button className="button primary" onClick={()=>this.setState({broken:false})}>Retry</button></div> : this.props.children;}
}
const readRoute=()=>{
  const raw=window.location.hash.slice(1);
  const [path,query]=raw.split('?');
  const [name,encoded]=path.split('/');
  if(name==='budget')return {name,query:query||''};
  if(name==='plan')return {name,encoded};
  if(name==='itinerary' || name==='history' || name==='account' || name==='catalog')return {name};
  if(name==='destination'&&encoded){try{const city=decodeURIComponent(encoded).trim().slice(0,100);if(city)return {name,place:featured.find(p=>p.city===city)||{city,country:''}};}catch{/* Malformed route falls through to Explore. */}}
  return {name:'explore'};
};
function DataSources(){
  const [rows,setRows]=useState(null);
  const [failed,setFailed]=useState(false);
  const load=async()=>{
    if(rows||failed)return;
    try{
      const response=await fetch('/api/v1/travel/plan/sources');
      if(!response.ok)throw new Error('sources unavailable');
      const body=await response.json();
      setRows(Array.isArray(body.sources)?body.sources:[]);
    }catch{setFailed(true);}
  };
  return <details onToggle={(event)=>{if(event.currentTarget.open)load();}}><summary>Data sources</summary>
    <p>Every amount is a dated public listing, not a live fare and not an availability check. Each row on a plan cites its own source and the date it was read.</p>
    {failed&&<p>The source list could not be loaded in this browser. Plan rows still cite their own source and date.</p>}
    {rows===null&&!failed&&<p>Loading the source list…</p>}
    {rows&&rows.length>0&&<ul>{rows.map(source=><li key={source.url}><a href={source.url}>{source.publisher}</a> · read {source.retrieved_at}</li>)}</ul>}
  </details>;
}

export default function Shell() {
  const [route,setRoute]=useState(readRoute);
  const [open,setOpen]=useState(false);
  const [toast,setToast]=useState('');
  const [items,setItems]=useStored('staysense-plan-v1');
  const [history,setHistory]=useStored('staysense-history-v1');
  useEffect(()=>{const handler=()=>{setRoute(readRoute());setOpen(false);};window.addEventListener('hashchange',handler);return ()=>window.removeEventListener('hashchange',handler);},[]);
  useEffect(()=>{if(!window.location.hash)return;
    const focus=()=>{const heading=document.querySelector('main h1');if(!(heading instanceof HTMLElement))return false;heading.focus({preventScroll:true});window.scrollTo(0,0);return true;};
    if(focus())return;
    const observer=new MutationObserver(()=>{if(focus())observer.disconnect();});
    observer.observe(document.getElementById('content'),{childList:true,subtree:true});
    return ()=>observer.disconnect();},[route]);
  useEffect(()=>{if(!toast)return;const timeout=setTimeout(()=>setToast(''),4200);return ()=>clearTimeout(timeout);},[toast]);
  const go=(hash)=>{if(window.location.hash===hash)setOpen(false);else window.location.hash=hash;};
  const planLink=(entry)=>`#budget?d=${encodeURIComponent(entry.id)}${entry.budget?`&b=${entry.budget}`:''}`;
  const search=(place)=>{
    const entry={
      city:place.name||place.city,
      id:place.destination_id||'',
      budget:place.starting_price?.priced?Math.round(place.starting_price.floor_paise/100):null,
    };
    const next=[entry,...history.filter(p=>p.city!==entry.city)].slice(0,8);
    if(!setHistory(next))setToast('Search history couldn’t be saved on this device.');
    // A place with a city record opens the planner on it; anything else goes to the planner's own search.
    if(entry.id)go(planLink(entry)); else go('#budget');
  };
  const setPlan=(value,message)=>{const saved=setItems(value);setToast(saved?message:'Added for this visit only. Browser storage is unavailable.');};
  const saveStay=(stay)=>{
    const id=stayKey(stay);
    if(items.some(r=>r.id===id))return;
    const {hotel_name,city,country,area,price_usd}=stay;
    setPlan([...items,{id,day:1,label:hotel_name,stay:{hotel_name,city,country,area,price_usd}}],`${hotel_name} saved to Day 1.`);
  };
  const links=[{hash:'#budget',name:'Budget planner',icon:'sliders',current:route.name==='budget'},{hash:'#plan',name:'Itinerary builder',icon:'map',current:route.name==='plan'},{hash:'#explore',name:'Explore',icon:'compass',current:['explore','destination'].includes(route.name)},{hash:'#history',name:'Recent searches',icon:'history',current:route.name==='history'},{hash:'#itinerary',name:'My itinerary',icon:'calendar',current:route.name==='itinerary'},{hash:'#account',name:'Account',icon:'pin',current:route.name==='account'}];
  return <>
    <a className="skip" href="#content" onClick={e=>{e.preventDefault();document.getElementById('content').focus();}}>Skip to content</a>
    <header className="site-header"><div className="layout masthead"><a href="#budget" className="brand"><img src="/mark.svg" width="38" height="38" alt=""/><span>StaySense<small>TRAVEL INTELLIGENCE</small></span></a>
      <div className="mobile-controls"><a className="button primary mobile-plan" href="#budget">Plan a trip</a><button className="icon-button mobile-menu" type="button" aria-expanded={open} aria-controls="main-navigation" aria-label={open?'Close navigation':'Open navigation'} onClick={()=>setOpen(v=>!v)}><Icon name={open?'close':'menu'}/></button></div>
      <nav id="main-navigation" className={`main-nav${open?' is-open':''}`} aria-label="Main navigation" onKeyDown={e=>{if(e.key==='Escape'&&open){setOpen(false);const menu=document.querySelector('.mobile-menu');if(menu instanceof HTMLElement)menu.focus();}}}>{links.map(link=><a key={link.hash} href={link.hash} className={link.hash==='#itinerary'?'trip-nav':''} onClick={()=>setOpen(false)} aria-current={link.current?'page':undefined}><Icon name={link.icon} size={17}/>{link.name}{link.hash==='#itinerary'&&items.length>0&&<span className="plan-count">{items.length}</span>}</a>)}</nav>
    </div></header>
    <main id="content" tabIndex={-1}><PanelBoundary key={route.name}><Suspense fallback={<div className="layout empty-box" role="status">Loading your workspace…</div>}>
      {route.name==='budget' && <Budget/>}
      {route.name==='plan' && <Planner key={route.encoded || 'planner'} encoded={route.encoded}/>}
      {route.name==='explore' && <Explore onSearch={search} onHistory={()=>go('#history')}/>}
      {route.name==='catalog' && <Catalog onSearch={(place)=>{const next=[{city:place.city},...history.filter(p=>p.city!==place.city)].slice(0,8);if(!setHistory(next))setToast('Search history couldn’t be saved on this device.');go(`#destination/${encodeURIComponent(place.city)}`);}} onHistory={()=>go('#history')}/>}
      {route.name==='destination' && <Workspace key={route.place.city} destination={route.place} onSave={saveStay} saved={items.filter(i=>i.stay).map(i=>i.stay)}/>}
      {route.name==='itinerary' && <Itinerary items={items} onChange={setPlan} onExplore={()=>go('#explore')}/>}
      {route.name==='account' && <Account/>}
      {route.name==='history' && <section className="workspace layout"><header className="workspace-top"><p className="eyebrow"><i/> PICK UP WHERE YOU LEFT OFF</p><h1 tabIndex={-1}>Recent searches</h1><p>Search history stays in this browser.</p></header>{history.length ? <div className="history-list"><ul>{history.map(entry=><li key={entry.city}><button className="button subtle" onClick={()=>{if(entry.id)go(planLink(entry));else search(entry);}}><Icon name="pin" size={18}/>{entry.city}{entry.budget?<span className="history-budget">budget ₹{Number(entry.budget).toLocaleString('en-IN')}</span>:null}<Icon name="arrow" size={18}/></button></li>)}</ul><button className="button subtle" onClick={()=>{const saved=setHistory([]);setToast(saved?'Search history cleared.':'Search history cleared for this visit only.');}}>Clear search history</button></div> : <div className="empty-box"><h2>No recent searches</h2><p>Destinations you search will show up here.</p><button className="button primary" onClick={()=>go('#explore')}>Explore destinations</button></div>}</section>}
    </Suspense></PanelBoundary></main>
    <footer className="site-footer"><div className="layout footer-inner"><div><strong>StaySense</strong><p>Travel research and personal trip planning. Photographs are licensed images shown under the licence printed with each one; none is presented as a property's own room or a restaurant's own plate.</p></div><DataSources/><details><summary>Photo credits</summary><ul>{featured.map(p=><li key={p.city}><a href={p.source}>{p.city}: {p.author}</a> · <a href={p.license}>CC BY-SA</a> (resized and displayed cropped)</li>)}</ul></details></div></footer>
    <div className="toast-container" role="status" aria-live="polite">{toast&&<div className="toast-copy"><Icon name="info" size={18}/>{toast}</div>}</div>
  </>;
}

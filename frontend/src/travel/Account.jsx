import {useEffect,useState} from 'react';
import {Icon} from './icons';
import {accountLogin,accountLogout,accountMe,accountRegister,deleteTrip,savedTrips} from './client';

const EMPTY={email:'',password:''};

export default function Account() {
  const [state,setState]=useState({status:'loading'});
  const [mode,setMode]=useState('signin');
  const [form,setForm]=useState(EMPTY);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [trips,setTrips]=useState(null);

  useEffect(()=>{
    let live=true;
    accountMe().then(me=>{if(!live)return;setState(me);})
      .catch(()=>{if(live)setState({status:'unreachable'});});
    return ()=>{live=false;};
  },[]);

  useEffect(()=>{
    if(state.status!=='signed_in'){setTrips(null);return;}
    let live=true;
    savedTrips().then(result=>{if(live&&Array.isArray(result.trips))setTrips(result.trips);}).catch(()=>{if(live)setTrips([]);});
    return ()=>{live=false;};
  },[state.status]);

  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError('');
    try {
      const result=mode==='signup'?await accountRegister(form.email,form.password):await accountLogin(form.email,form.password);
      if(result.status==='signed_in'){setState({status:'signed_in',email:result.email,since:result.since});setForm(EMPTY);}
      else setError(result.message||'That did not work. Check the email and password.');
    } catch { setError('The account service could not be reached. Try again.'); }
    setBusy(false);
  }

  async function signOut() {
    setBusy(true);
    try { await accountLogout(); } catch { /* the cookie is cleared on the next load either way */ }
    setState({status:'signed_out'});
    setBusy(false);
  }

  if(state.status==='loading') return <section className="workspace layout"><div className="empty-box" role="status">Checking your account…</div></section>;

  if(state.status==='unavailable'||state.status==='unreachable') return <section className="workspace layout account-page" aria-labelledby="account-heading">
    <header className="workspace-top"><p className="eyebrow"><i/> YOUR ACCOUNT</p><h1 id="account-heading" tabIndex={-1}>Accounts are not switched on</h1>
      <p>{state.message||'The account service could not be reached.'} Trips you build here are kept in this browser, on this device.</p></header>
    <div className="empty-box"><h2>Nothing to sign in to yet</h2><p>Until a database is connected, this page says so rather than showing a sign-in box that forgets you.</p><a className="button primary" href="#budget">Plan a trip instead</a></div>
  </section>;

  if(state.status==='signed_in') return <section className="workspace layout account-page" aria-labelledby="account-heading">
    <header className="workspace-top"><p className="eyebrow"><i/> YOUR ACCOUNT</p><h1 id="account-heading" tabIndex={-1}>Signed in</h1>
      <p>{state.email}. Trips you save are kept in your account and follow you to any device.</p></header>
    <div className="workspace-grid"><aside className="workspace-sidebar"><div className="account-panel">
      <h2>Session</h2>
      <p className="cost-basis">Signed in since {String(state.since||'').slice(0,10)}. The session ends when you sign out or after 30 days.</p>
      <button className="button subtle" type="button" onClick={signOut} disabled={busy}>{busy?'Signing out…':'Sign out'}</button>
    </div></aside>
      <div className="timeline"><section className="day"><div className="day-body"><h2>Saved trips</h2>
        {trips===null?<p>Loading your trips…</p>:trips.length===0?<p>No trips saved yet. Price a trip on the budget planner and save it there.</p>:
          <ul className="saved-trips">{trips.map(trip=><li key={trip.id}><div><h3>{trip.title}</h3><p className="cost-basis">{trip.payload?.destination_label||trip.payload?.destination} · {trip.payload?.travellers} travellers, {trip.payload?.days} days · saved {String(trip.updated_at||'').slice(0,10)}</p></div>
            <div className="row-actions"><a className="button subtle" href="#itinerary">Open</a><button className="icon-button" type="button" aria-label={`Delete ${trip.title}`} onClick={async()=>{try{await deleteTrip(trip.id);}catch{/* re-read on the next visit */}setTrips(rows=>rows.filter(row=>row.id!==trip.id));}}><Icon name="close" size={17}/></button></div></li>)}</ul>}
      </div></section></div></div>
  </section>;

  return <section className="workspace layout account-page" aria-labelledby="account-heading">
    <header className="workspace-top"><p className="eyebrow"><i/> YOUR ACCOUNT</p><h1 id="account-heading" tabIndex={-1}>{mode==='signup'?'Create an account':'Sign in'}</h1>
      <p>An account keeps your saved trips in the app instead of one browser. It stores an email address and a hashed password, nothing else.</p></header>
    <div className="workspace-grid"><aside className="workspace-sidebar">
      <form className="itinerary-form" onSubmit={submit}>
        <h2>{mode==='signup'?'New account':'Welcome back'}</h2>
        <label>Email<input type="email" autoComplete="email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})} required maxLength={254}/></label>
        <label>Password<input type="password" autoComplete={mode==='signup'?'new-password':'current-password'} value={form.password} onChange={e=>setForm({...form,password:e.target.value})} required minLength={mode==='signup'?8:1}/></label>
        {error&&<p className="field-error" role="alert">{error}</p>}
        <button className="button primary" type="submit" disabled={busy}>{busy?'Working…':(mode==='signup'?'Create account':'Sign in')}</button>
        <button className="text-button" type="button" onClick={()=>{setMode(mode==='signup'?'signin':'signup');setError('');}}>{mode==='signup'?'I already have an account':'Create an account instead'}</button>
      </form>
    </aside>
      <div className="timeline"><section className="day"><div className="day-body"><h2>What an account changes</h2>
        <ul className="note-list"><li>Saved trips live in the account, so a trip saved on your phone opens on your laptop.</li><li>Without an account, trips stay in this browser and are lost when its storage is cleared.</li><li>Passwords are stored as a salted PBKDF2 hash, never in the clear. The session is an HttpOnly cookie.</li></ul>
      </div></section></div></div>
  </section>;
}

import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const p = await b.newPage({viewport:{width:1440,height:1100}});
const errs=[]; p.on('pageerror',e=>errs.push(String(e))); p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'networkidle'});
await p.waitForTimeout(3000);
const body = await p.evaluate(async()=>{
  const r = await fetch('/api/v1/travel/plan/budget',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({origin:'bengaluru',destination:'jaipur',budget:{amount:12000,scope:'total'},travellers:2,days:3})});
  return r.json();
});
console.log('state', body.plan?.feasibility?.state, '| floor', body.plan?.totals?.floor_paise, '| expected', body.plan?.totals?.expected_paise, '| budget', body.request?.budget?.total_paise);
// show it in the UI via the ask box
await p.fill('#ask-input','3 days in Jaipur with 12000 rupees for 2').catch(()=>{});
await p.waitForTimeout(300);
const ask = await p.$('#ask-input');
if (ask) { await p.getByRole('button',{name:/Plan it|Read it|Plan this/}).first().click().catch(()=>{}); await p.waitForTimeout(4000); }
await p.screenshot({path:'/home/sandbox/shots/jaipur-plan.png'});
console.log('errs', errs.length, errs.slice(0,2));
await b.close();

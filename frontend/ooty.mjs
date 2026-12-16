import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [1440,390]) {
  const p = await b.newPage({viewport:{width:w,height:1100}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e))); p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'networkidle'});
  await p.waitForTimeout(2500);
  const input = await p.$('#city-input');
  if (input) { await input.fill('ooty'); await input.press('Enter'); }
  await p.waitForTimeout(2000);
  await p.screenshot({path:`/home/sandbox/shots/ooty-${w}.png`});
  console.log(w, 'overflow', await p.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth), 'errs', errs.length);
  await p.close();
}
await b.close();

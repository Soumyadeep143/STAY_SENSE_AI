import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [1440,390]) {
  const p = await b.newPage({viewport:{width:w,height:1200}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e))); p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'networkidle'});
  await p.waitForTimeout(2500);
  await p.fill('#ask-input','4 days in Rishikesh with 15000 rupees for 2');
  await p.getByRole('button',{name:'Plan it'}).click();
  await p.waitForTimeout(4500);
  await p.screenshot({path:`/home/sandbox/shots/rsh-${w}.png`});
  console.log(w, (await p.locator('.budget-pin').textContent().catch(()=>''))?.trim().slice(0,85), '| overflow', await p.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth), '| errs', errs.length);
  await p.close();
}
await b.close();

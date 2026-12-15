import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[390,844],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e).slice(0,160)));
  await p.goto('http://127.0.0.1:4180/#budget', {waitUntil:'networkidle'});
  await p.fill('#city-input','lis');
  await p.waitForTimeout(1200);
  console.log(w,'lisbon rows', await p.locator('.city-results li').count(), (await p.locator('.city-results').innerText().catch(()=>'')).slice(0,140).replace(/\n/g,' | '));
  await p.screenshot({path:`/home/sandbox/shots/city-${w}-lisbon.png`});
  await p.click('.city-results button >> nth=0');
  await p.waitForTimeout(700);
  console.log(w,'picked', (await p.locator('.city-picked').innerText().catch(()=>'NO NOTE')).slice(0,150));
  await p.screenshot({path:`/home/sandbox/shots/city-${w}-picked.png`});
  await p.fill('#city-input','manali');
  await p.waitForTimeout(1200);
  await p.click('.city-results button >> nth=0');
  await p.waitForTimeout(800);
  console.log(w,'dest value', await p.locator('select').nth(1).inputValue());
  console.log(w,'errs', errs.join(';')||'none');
  await p.close();
}
await b.close();

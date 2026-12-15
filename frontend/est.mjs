import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[390,844],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e).slice(0,160)));
  await p.goto('http://127.0.0.1:4180/#budget', {waitUntil:'networkidle'});
  await p.fill('#city-input','lisbon');
  await p.waitForTimeout(1300);
  await p.locator('.city-results li').first().locator('button').click();
  await p.waitForTimeout(500);
  await p.click('button:has-text("Estimate the cost of being there")');
  await p.waitForTimeout(1800);
  console.log(w,'lines', await p.locator('.estimate-lines li').count(), '|', (await p.locator('.estimate').innerText()).slice(0,180).replace(/\n/g,' | '));
  console.log(w,'overflow', await p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth), 'errs', errs.join(';')||'none');
  await p.locator('.city-picked-follow').screenshot({path:`/home/sandbox/shots/est-${w}.png`});
  await p.close();
}
await b.close();

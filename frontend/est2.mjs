import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[390,844],[768,1024],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e).slice(0,150)));
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle', timeout:60000});
  await p.fill('#city-input','kathmandu');
  await p.waitForTimeout(1400);
  await p.locator('.city-results li').first().locator('button').click();
  await p.waitForTimeout(400);
  await p.click('button:has-text("Estimate the cost of being there")');
  await p.waitForTimeout(1800);
  console.log(w,'lines', await p.locator('.estimate-lines li').count(), 'overflow', await p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth), 'errs', errs.join(';')||'none');
  await p.locator('.city-picked-follow').screenshot({path:`/home/sandbox/shots/live-est-${w}.png`});
  await p.close();
}
await b.close();

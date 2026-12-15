import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[390,844],[768,1024],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e).slice(0,150)));
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle', timeout:60000});
  await p.fill('#city-input','lisbon');
  await p.waitForTimeout(1400);
  await p.locator('.city-results li').first().locator('button').click();
  await p.waitForTimeout(600);
  await p.locator('.city-search').scrollIntoViewIfNeeded();
  const overflow = await p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
  console.log(w,'overflow',overflow,'errs',errs.join(';')||'none');
  await p.locator('.city-search').screenshot({path:`/home/sandbox/shots/world-${w}.png`});
  await p.locator('.city-picked').screenshot({path:`/home/sandbox/shots/world-picked-${w}.png`}).catch(()=>{});
  await p.close();
}
await b.close();

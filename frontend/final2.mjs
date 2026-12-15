import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[390,844],[768,1024],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e).slice(0,150)));
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle', timeout:60000});
  await p.waitForTimeout(1900);
  const world=p.locator('.home-cards-block').nth(1);
  await world.scrollIntoViewIfNeeded();
  await p.waitForTimeout(400);
  await world.screenshot({path:`/home/sandbox/shots/f-world-${w}.png`});
  console.log(w,'world cards', await world.locator('button').count(), 'overflow', await p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth), 'errs', errs.join(';')||'none');
  await p.close();
}
await b.close();

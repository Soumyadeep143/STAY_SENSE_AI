import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[390,844],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e).slice(0,160)));
  await p.goto('http://127.0.0.1:4180/#budget', {waitUntil:'networkidle'});
  await p.waitForTimeout(1800);
  console.log(w,'world block', await p.locator('#home-world').count(), '|', (await p.locator('.home-cards-block').nth(1).innerText().catch(()=>'NONE')).slice(0,170).replace(/\n/g,' | '));
  console.log(w,'overflow', await p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth), 'errs', errs.join(';')||'none');
  await p.screenshot({path:`/home/sandbox/shots/home2-${w}.png`});
  await p.locator('.home-cards-block').nth(1).locator('button').first().click();
  await p.waitForTimeout(900);
  console.log(w,'after pick', (await p.locator('.city-picked').innerText().catch(()=>'NO NOTE')).slice(0,90));
  await p.close();
}
await b.close();

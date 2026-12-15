import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[390,844],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e).slice(0,150)));
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle', timeout:60000});
  await p.waitForTimeout(1200);
  await p.evaluate(()=>window.scrollTo(0, document.body.scrollHeight));
  await p.click('summary:has-text("Data sources")');
  await p.waitForTimeout(1500);
  const items = await p.evaluate(()=>document.querySelectorAll('.site-footer details ul li').length);
  const overflow = await p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
  console.log(w,'sourceRows',items,'overflow',overflow,'errs',errs.join(';')||'none');
  await p.locator('.site-footer').screenshot({path:`/home/sandbox/shots/foot-${w}.png`});
  await p.close();
}
await b.close();

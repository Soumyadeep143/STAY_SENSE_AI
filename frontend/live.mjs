import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[1440,1000],[390,844]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  const errs=[]; p.on('pageerror', e=>errs.push(String(e).slice(0,200)));
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle', timeout:60000});
  await p.waitForTimeout(2000);
  const txt = await p.evaluate(()=>document.body.innerText);
  console.log(w, 'len', txt.length, 'head:', txt.slice(0,160).replace(/\n/g,' | '));
  console.log(w, 'errs', errs.join(';') || 'none');
  await p.screenshot({path:`/home/sandbox/shots/live-home-${w}.png`});
  await p.close();
}
await b.close();

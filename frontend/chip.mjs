import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [1440,390]) {
  const p = await b.newPage({viewport:{width:w,height:1000}});
  await p.goto('https://staysense-soumyadeep.vercel.app/', {waitUntil:'networkidle'});
  await p.waitForTimeout(2500);
  const cards = await p.$$('.home-card');
  if (cards.length) { await cards[cards.length-1].scrollIntoViewIfNeeded(); }
  await p.waitForTimeout(1200);
  await p.screenshot({path:`/home/sandbox/shots/chip-${w}.png`, fullPage:false});
  const ow = await p.evaluate(()=>document.documentElement.scrollWidth - window.innerWidth);
  console.log(w, 'overflow', ow);
  await p.close();
}
await b.close();

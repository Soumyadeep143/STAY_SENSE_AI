import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [1440,390]) {
  const p = await b.newPage({viewport:{width:w,height:1000}});
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle'});
  await p.waitForTimeout(3500);
  const h = await p.$('#home-world');
  console.log(w, 'home-world', !!h);
  if (h) { const box = await h.boundingBox(); await p.evaluate(y=>window.scrollTo(0,y-40), box.y); await p.waitForTimeout(900); }
  await p.screenshot({path:`/home/sandbox/shots/chip-${w}.png`});
  const chips = await p.evaluate(()=>[...document.querySelectorAll('#home-world + ul .chip, #home-world ~ ul .chip')].slice(0,4).map(c=>({t:c.textContent.trim(), w:Math.round(c.getBoundingClientRect().width), card:Math.round(c.parentElement.getBoundingClientRect().width)})));
  console.log(w, JSON.stringify(chips));
  console.log(w,'overflow', await p.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth));
  await p.close();
}
await b.close();

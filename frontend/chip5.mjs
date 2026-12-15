import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [1440,390]) {
  const p = await b.newPage({viewport:{width:w,height:1100}});
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'networkidle'});
  await p.waitForTimeout(3500);
  const h = await p.$('#home-world');
  const box = await h.boundingBox();
  await p.evaluate(y=>window.scrollTo(0,y-30), box.y);
  await p.waitForTimeout(800);
  await p.screenshot({path:`/home/sandbox/shots/chip-${w}.png`});
  console.log(w, JSON.stringify(await p.evaluate(()=>{
    const cs=[...document.querySelectorAll('.home-card .chip')].slice(0,3).map(c=>({t:c.textContent.trim(),w:Math.round(c.getBoundingClientRect().width)}));
    return {cs, of:document.documentElement.scrollWidth-window.innerWidth};
  })));
  await p.close();
}
await b.close();

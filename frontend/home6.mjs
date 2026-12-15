import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [1440,768,390]) {
  const p = await b.newPage({viewport:{width:w,height:1100}});
  const errs=[]; p.on('console',m=>{if(m.type()==='error')errs.push(m.text())}); p.on('pageerror',e=>errs.push(String(e)));
  await p.goto('http://127.0.0.1:4180/#budget',{waitUntil:'networkidle'});
  await p.waitForTimeout(3500);
  const h = await p.$('#home-world'); const box = await h.boundingBox();
  await p.evaluate(y=>window.scrollTo(0,y-20), box.y);
  await p.waitForTimeout(1200);
  await p.screenshot({path:`/home/sandbox/shots/w-${w}.png`});
  console.log(w, JSON.stringify(await p.evaluate(()=>({
    imgs:[...document.querySelectorAll('#home-world')].length,
    worldImgs:[...document.querySelectorAll('.home-cards-block:last-of-type .home-card-image')].length,
    credits:[...document.querySelectorAll('.home-card-credit')].map(c=>c.textContent.trim()).slice(0,3),
    overflow:document.documentElement.scrollWidth-window.innerWidth,
  }))), 'errs', errs.length);
  await p.close();
}
await b.close();

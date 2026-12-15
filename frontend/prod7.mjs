import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [1440,768,390]) {
  const p = await b.newPage({viewport:{width:w,height:1100}});
  const errs=[]; p.on('console',m=>{if(m.type()==='error')errs.push(m.text())}); p.on('pageerror',e=>errs.push(String(e)));
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'networkidle'});
  await p.waitForTimeout(4000);
  const h = await p.$('#home-world'); const box = await h.boundingBox();
  await p.evaluate(y=>window.scrollTo(0,y-20), box.y);
  await p.waitForTimeout(1500);
  await p.screenshot({path:`/home/sandbox/shots/pw-${w}.png`});
  const info = await p.evaluate(()=>{
    const cards=[...document.querySelectorAll('#home-world')].length;
    const imgs=[...document.querySelectorAll('.home-cards img')];
    const broken=imgs.filter(i=>i.complete&&i.naturalWidth===0).length;
    return {cards, images:imgs.length, broken, credits:[...document.querySelectorAll('.home-card-credit')].length,
      overflow:document.documentElement.scrollWidth-window.innerWidth};
  });
  console.log(w, JSON.stringify(info), 'errs', errs.length, errs.slice(0,2));
  await p.close();
}
await b.close();

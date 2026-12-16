import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [1440,768,390]) {
  const p = await b.newPage({viewport:{width:w,height:1000}});
  await p.goto('https://staysense-soumyadeep.vercel.app/#account',{waitUntil:'networkidle'});
  await p.waitForTimeout(2500);
  await p.screenshot({path:`/home/sandbox/shots/pa-${w}.png`});
  console.log(w, JSON.stringify(await p.evaluate(()=>({
    h1:document.querySelector('main h1')?.textContent?.trim(),
    overflow:document.documentElement.scrollWidth-window.innerWidth,
    navWrapped: (()=>{const n=document.querySelector('.main-nav'); return n? n.scrollWidth > n.clientWidth+1 : null;})(),
  }))));
  await p.close();
}
const p = await b.newPage({viewport:{width:1440,height:1000}});
await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'networkidle'});
await p.waitForTimeout(3000);
await p.getByRole('button',{name:/Bengaluru to Manali/}).first().click();
await p.waitForTimeout(3500);
console.log('save note:', (await p.locator('.trip-save, .trip-save-note').first().textContent())?.trim().slice(0,140));
await p.screenshot({path:'/home/sandbox/shots/pa-plan.png'});
await b.close();

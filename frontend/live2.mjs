import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const tabs=['Overview','Transport','Stays','Food','Attractions','Itinerary','Budget','Map'];
for (const [w,h] of [[768,1100],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle', timeout:60000});
  await p.waitForTimeout(1200);
  await p.fill('input[type=number] >> nth=0','5000').catch(()=>{});
  await p.click('button:has-text("Check this trip")').catch(()=>{});
  await p.waitForTimeout(2500);
  const clip = await p.evaluate(()=>{const b=document.querySelector('.brand'); const r=b.getBoundingClientRect(); return {brandRight:Math.round(r.right), navLeft:Math.round(document.querySelector('.main-nav').getBoundingClientRect().left), overflow: document.documentElement.scrollWidth-document.documentElement.clientWidth};});
  console.log(w, JSON.stringify(clip));
  for (const t of tabs) {
    await p.click(`button[role=tab]:has-text("${t}"), .budget-tabs button:has-text("${t}")`).catch(async()=>{await p.click(`text=${t}`).catch(()=>{});});
    await p.waitForTimeout(700);
    await p.screenshot({path:`/home/sandbox/shots/f-${w}-${t.toLowerCase()}.png`});
  }
  await p.close();
}
await b.close();

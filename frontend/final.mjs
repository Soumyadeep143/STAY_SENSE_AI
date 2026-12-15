import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const tabs=['Overview','Transport','Stays','Food','Attractions','Itinerary','Budget','Map'];
for (const [w,h] of [[390,844],[768,1100],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle', timeout:60000});
  await p.waitForTimeout(1200);
  await p.screenshot({path:`/home/sandbox/shots/z-${w}-home.png`});
  await p.fill('input[type=number] >> nth=0','5000').catch(()=>{});
  await p.click('button:has-text("Check this trip")').catch(()=>{});
  await p.waitForTimeout(2600);
  const ov = await p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
  console.log(w,'overflow',ov);
  for (const t of tabs) {
    await p.click(`button:has-text("${t}")`).catch(()=>{});
    await p.waitForTimeout(650);
    await p.screenshot({path:`/home/sandbox/shots/z-${w}-${t.toLowerCase()}.png`});
  }
  await p.close();
}
await b.close();

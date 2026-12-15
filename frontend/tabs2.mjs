import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const TABS=['Overview','Transport','Stays','Food','Attractions','Itinerary','Budget','Map'];
for (const [w,h] of [[390,1000],[768,1100],[1440,1000]]) {
  const p = await b.newPage({ viewport:{width:w,height:h} });
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'domcontentloaded',timeout:45000});
  await p.waitForSelector('.home-card',{timeout:30000});
  await p.locator('.home').scrollIntoViewIfNeeded(); await p.waitForTimeout(600);
  await p.screenshot({path:`/home/sandbox/shots/t-${w}-home.png`});
  await p.getByRole('button',{name:/Check this trip/}).click();
  await p.waitForSelector('[role=tab]',{timeout:60000});
  for (const t of TABS) {
    await p.getByRole('tab',{name:t}).click();
    await p.locator('.trip-tabs').scrollIntoViewIfNeeded();
    for (let y=0;y<3000;y+=400){ await p.evaluate(v=>window.scrollBy(0,v),400); await p.waitForTimeout(35); }
    await p.locator('.trip-tabs').scrollIntoViewIfNeeded();
    await p.waitForTimeout(500);
    await p.screenshot({path:`/home/sandbox/shots/t-${w}-${t.toLowerCase()}.png`});
  }
  await p.close();
}
await b.close();
console.log('shot');

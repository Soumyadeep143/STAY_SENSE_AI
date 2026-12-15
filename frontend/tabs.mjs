import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const TABS=['Overview','Transport','Stays','Food','Attractions','Itinerary','Budget','Map'];
const report=[];
for (const [w,h] of [[390,844],[768,1024],[1440,900]]) {
  const p = await b.newPage({ viewport:{width:w,height:h} });
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'domcontentloaded',timeout:45000});
  await p.waitForSelector('.home-card',{timeout:30000});
  if(w===1440) await p.screenshot({path:'/home/sandbox/shots/t-1440-home.png'});
  if(w===390) await p.screenshot({path:'/home/sandbox/shots/t-390-home.png'});
  await p.getByRole('button',{name:/Check this trip/}).click();
  await p.waitForSelector('[role=tab]',{timeout:60000});
  for (const t of TABS) {
    await p.getByRole('tab',{name:t}).click();
    await p.waitForTimeout(350);
    for (let y=0;y<4000;y+=500){ await p.evaluate(v=>window.scrollTo(0,v),y); await p.waitForTimeout(40); }
    await p.evaluate(()=>window.scrollTo(0,0)); await p.waitForTimeout(200);
    const m = await p.evaluate(()=>({ov:document.documentElement.scrollWidth>window.innerWidth+1,
      panel:(document.querySelector('[role=tabpanel]')?.innerText||'').length}));
    report.push([w,t,m.ov,m.panel]);
    await p.screenshot({path:`/home/sandbox/shots/t-${w}-${t.toLowerCase()}.png`});
  }
  await p.close();
}
console.log(report.map(r=>r.join(' ')).join('\n'));
await b.close();

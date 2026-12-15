import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h,name] of [[390,844,'v4-390'],[768,1024,'v4-768'],[1440,900,'v4-1440']]) {
  const p = await b.newPage({ viewport:{width:w,height:h} });
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'domcontentloaded',timeout:45000});
  await p.waitForSelector('form select',{timeout:30000});
  const sels = await p.$$('form select');
  await sels[0].selectOption('bengaluru'); await sels[1].selectOption('manali');
  await p.fill('form input[type=number]','5000'); await p.click('form button[type=submit]');
  await p.waitForSelector('.cost-row',{timeout:60000});
  for (let y=0;y<6000;y+=500){ await p.evaluate(v=>window.scrollTo(0,v),y); await p.waitForTimeout(60); }
  await p.evaluate(()=>{const r=document.querySelectorAll('.cost-row')[2]; r.scrollIntoView({block:'center'});});
  await p.waitForTimeout(500);
  await p.screenshot({path:`/home/sandbox/shots/${name}-a.png`});
  await p.evaluate(()=>window.scrollBy(0,520)); await p.waitForTimeout(400);
  await p.screenshot({path:`/home/sandbox/shots/${name}-b.png`});
  const coll = await p.evaluate(()=>{
    const bar=document.querySelector('.budget-pin').getBoundingClientRect();
    const rows=[...document.querySelectorAll('.cost-row')].map(r=>r.getBoundingClientRect());
    const under=rows.filter(r=>r.top<bar.bottom&&r.bottom>bar.top).length;
    const widths=[...document.querySelectorAll('.cost-row')].filter(r=>r.scrollWidth>r.clientWidth+1).length;
    return {under, widths, bar:[Math.round(bar.top),Math.round(bar.height)]};
  });
  console.log(name, JSON.stringify(coll));
  await p.close();
}
await b.close();

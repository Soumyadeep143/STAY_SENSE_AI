import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h,name] of [[390,844,'table-390'],[1440,900,'table-1440']]) {
  const p = await b.newPage({ viewport:{width:w,height:h} });
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'domcontentloaded',timeout:45000});
  await p.waitForSelector('form select',{timeout:30000}); const sels = await p.$$('form select');
  await sels[0].selectOption('bengaluru'); await sels[1].selectOption('manali');
  await p.fill('form input[type=number]','5000');
  await p.click('form button[type=submit]');
  await p.waitForSelector('table tbody tr',{timeout:60000});
  for (let y=0;y<3;y++){ await p.mouse.wheel(0,900); await p.waitForTimeout(250); }
  const el = await p.$('table');
  await el.screenshot({path:`/home/sandbox/shots/${name}.png`});
  const overflow = await p.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth+1);
  console.log(name,'h-overflow',overflow);
  await p.close();
}
await b.close();

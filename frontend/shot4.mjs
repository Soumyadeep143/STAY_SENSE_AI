import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h,name] of [[390,844,'v3-390'],[768,1024,'v3-768'],[1440,900,'v3-1440']]) {
  const p = await b.newPage({ viewport:{width:w,height:h} });
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'domcontentloaded',timeout:45000});
  await p.waitForSelector('form select',{timeout:30000});
  const sels = await p.$$('form select');
  await sels[0].selectOption('bengaluru'); await sels[1].selectOption('manali');
  await p.fill('form input[type=number]','5000');
  await p.click('form button[type=submit]');
  await p.waitForSelector('.cost-row',{timeout:60000});
  await p.evaluate(()=>document.querySelector('.budget-pin')?.scrollIntoView({block:'start'}));
  await p.waitForTimeout(400);
  await p.screenshot({path:`/home/sandbox/shots/${name}-verdict.png`});
  const list = await p.$('.cost-list'); await list.screenshot({path:`/home/sandbox/shots/${name}-costs.png`});
  console.log(name,'ok');
  await p.close();
}
await b.close();

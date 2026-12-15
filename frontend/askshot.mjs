import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const cases=[
  ['manali','I am travelling from Bangalore to Manali with a friend. My budget is ₹5,000 for 3 days.'],
  ['goa','I want to go from Bangalore to Goa with three friends. We have ₹15,000 total for 4 days.'],
  ['ask','Manali for 3 days with 2 people'],
];
for (const [w,h] of [[390,844],[768,1024],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  const errs=[]; p.on('pageerror',e=>errs.push(String(e).slice(0,150)));
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle', timeout:60000});
  await p.waitForTimeout(1200);
  await p.screenshot({path:`/home/sandbox/shots/ask-${w}-idle.png`});
  for (const [name,text] of cases) {
    await p.fill('#ask-input',text);
    await p.click('.ask-form button[type=submit]');
    await p.waitForTimeout(2200);
    const overflow = await p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
    console.log(w,name,'overflow',overflow);
    await p.screenshot({path:`/home/sandbox/shots/ask-${w}-${name}.png`});
  }
  console.log(w,'errs',errs.join(';')||'none');
  await p.close();
}
await b.close();

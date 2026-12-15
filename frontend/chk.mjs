import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const p = await b.newPage({ viewport:{width:390,height:844} });
await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'domcontentloaded'});
await p.waitForSelector('form select');
const sels = await p.$$('form select');
await sels[0].selectOption('bengaluru'); await sels[1].selectOption('manali');
await p.fill('form input[type=number]','5000'); await p.click('form button[type=submit]');
await p.waitForSelector('.cost-row');
console.log(await p.evaluate(()=>{
  const list=document.querySelector('.cost-list');
  const rows=[...document.querySelectorAll('.cost-row')];
  return {listScroll:list.scrollWidth, listClient:list.clientWidth, doc:document.documentElement.scrollWidth,
    overflowing: rows.map(r=>[r.querySelector('.cost-range')?.textContent, r.scrollWidth, r.clientWidth]).filter(x=>x[1]>x[2]+1)};
}));
await b.close();

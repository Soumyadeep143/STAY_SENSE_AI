import {chromium} from 'playwright';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
const p=await b.newPage({viewport:{width:1440,height:1000}});
await p.goto('https://staysense-soumyadeep.vercel.app/#budget?d=udaipur&b=12000&t=2&n=3&o=bengaluru&s=total',{waitUntil:'networkidle'});
await p.waitForSelector('.budget-pin');
await p.getByRole('button',{name:'Share this trip'}).click();
await p.waitForSelector('.share-link');
for (const sel of ['.budget-grid','.trip-dash','.trip-panel','.trip-share','.share-link']) {
  const r=await p.locator(sel).first().boundingBox();
  console.log(sel, JSON.stringify(r));
}
console.log('docScroll', await p.evaluate(()=>[document.documentElement.scrollWidth, document.documentElement.clientWidth]));
await b.close();

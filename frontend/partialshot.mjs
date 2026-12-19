import {chromium} from 'playwright';
const B='https://staysense-soumyadeep.vercel.app';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
for (const [w,h,tag] of [[1440,900,'1440'],[390,900,'390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  await p.goto(B+'/#explore',{waitUntil:'networkidle'});
  await p.getByLabel('Search a destination').fill('Udupi');
  await p.waitForSelector('.explore-results li',{timeout:20000});
  await p.waitForTimeout(600);
  await p.screenshot({path:`/home/sandbox/shots/partial-${tag}.png`});
  console.log(tag,'|',(await p.locator('.explore-results li').first().innerText()).replace(/\n+/g,' | ').slice(0,300));
  await p.close();
}
await b.close();

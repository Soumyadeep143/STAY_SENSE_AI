import {chromium} from 'playwright';
const B='https://staysense-soumyadeep.vercel.app';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
for (const [w,h,tag] of [[1440,900,'1440'],[390,900,'390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  await p.goto(B+'/#budget?d=shimla&b=20000&t=2&n=3',{waitUntil:'networkidle'});
  await p.waitForTimeout(2500);
  await p.screenshot({path:`/home/sandbox/shots/shimla-unpriced-${tag}.png`});
  console.log(tag,'|',(await p.locator('main').innerText()).replace(/\n+/g,' | ').slice(0,320));
  await p.close();
}
await b.close();

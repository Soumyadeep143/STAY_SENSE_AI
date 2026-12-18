import {chromium} from 'playwright';
const U='https://staysense-soumyadeep.vercel.app/#budget?d=amritsar&b=20000&t=2&n=3&o=bengaluru&s=total';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
for (const [w,h,tag] of [[1440,1000,'1440'],[390,1000,'390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  await p.goto(U,{waitUntil:'networkidle'});
  await p.waitForSelector('.budget-pin',{timeout:30000});
  await p.getByRole('tab',{name:'Budget'}).click();
  const row=p.locator('.cost-row').filter({hasText:'Train'}).first();
  await row.scrollIntoViewIfNeeded(); await p.waitForTimeout(400);
  await p.screenshot({path:`/home/sandbox/shots/verify-${tag}.png`});
  console.log(tag,'flag:',(await row.locator('.verify-flag').innerText()).slice(0,160));
  await p.close();
}
await b.close();

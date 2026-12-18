import {chromium} from 'playwright';
const U='http://127.0.0.1:4193/#budget?d=rishikesh&b=20000&t=2&n=3&o=bengaluru&s=total';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
for (const [w,h,tag] of [[1440,1000,'1440'],[390,1000,'390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  await p.goto(U,{waitUntil:'networkidle'});
  await p.waitForSelector('.budget-pin',{timeout:30000});
  await p.getByRole('tab',{name:'Budget'}).click();
  const row=p.locator('.cost-row').filter({hasText:'Train'}).first();
  await row.scrollIntoViewIfNeeded();
  await row.getByRole('button',{name:'Re-read this page'}).click();
  await p.waitForSelector('.local-recheck-result',{timeout:30000});
  await p.waitForTimeout(400);
  await row.scrollIntoViewIfNeeded();
  await p.screenshot({path:`/home/sandbox/shots/local-recheck-${tag}.png`});
  console.log(tag,'|',(await row.locator('.local-recheck-result').innerText()).replace(/\n+/g,' | ').slice(0,320));
  await p.close();
}
await b.close();

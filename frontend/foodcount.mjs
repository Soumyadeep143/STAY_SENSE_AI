import {chromium} from 'playwright';
const U='https://staysense-soumyadeep.vercel.app/#budget?d=udaipur&b=12000&t=2&n=3&o=bengaluru&s=total';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
for (const [w,h,name] of [[1440,1100,'foodcount-1440'],[390,1000,'foodcount-390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  await p.goto(U,{waitUntil:'networkidle'});
  await p.waitForSelector('.budget-pin',{timeout:30000});
  await p.getByRole('tab',{name:'Budget'}).click();
  const row=p.locator('.cost-row').filter({hasText:'Food'}).first();
  await row.scrollIntoViewIfNeeded(); await p.waitForTimeout(400);
  await p.screenshot({path:`/home/sandbox/shots/${name}.png`});
  console.log(name,'|',(await row.innerText()).replace(/\n+/g,' | ').slice(0,420));
  await p.close();
}
await b.close();

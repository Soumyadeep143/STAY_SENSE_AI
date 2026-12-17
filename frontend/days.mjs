import {chromium} from 'playwright';
const U='https://staysense-soumyadeep.vercel.app/#budget?d=udaipur&b=12000&t=2&n=3&o=bengaluru&s=total';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
for (const [w,h,name] of [[1440,1300,'days-1440'],[390,1400,'days-390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  await p.goto(U,{waitUntil:'networkidle'});
  await p.waitForSelector('.budget-pin',{timeout:30000});
  await p.getByRole('tab',{name:'Itinerary'}).click();
  await p.waitForSelector('.day-list',{timeout:15000});
  await p.locator('.day-list').scrollIntoViewIfNeeded();
  await p.waitForTimeout(400);
  await p.screenshot({path:`/home/sandbox/shots/${name}.png`});
  console.log(name, (await p.locator('.day-list').innerText()).replace(/\n+/g,' | ').slice(0,700));
  await p.close();
}
await b.close();

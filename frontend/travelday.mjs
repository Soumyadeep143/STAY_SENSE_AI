import {chromium} from 'playwright';
const U='https://staysense-soumyadeep.vercel.app/#budget?d=udaipur&b=12000&t=2&n=3&o=bengaluru&s=total';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
for (const [w,h,name] of [[1440,1500,'travelday-1440'],[390,1600,'travelday-390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  await p.goto(U,{waitUntil:'networkidle'});
  await p.waitForSelector('.budget-pin',{timeout:30000});
  await p.getByRole('tab',{name:'Itinerary'}).click();
  await p.waitForSelector('.day-overflow',{timeout:15000});
  await p.locator('.day-list').scrollIntoViewIfNeeded();
  await p.waitForTimeout(400);
  await p.screenshot({path:`/home/sandbox/shots/${name}.png`});
  console.log(name, 'overflow:', (await p.locator('.day-overflow').innerText()).replace(/\n+/g,' | ').slice(0,400));
  if (w===1440) {
    await p.emulateMedia({media:'print'});
    await p.waitForTimeout(500);
    await p.screenshot({path:'/home/sandbox/shots/travelday-print-1440.png',fullPage:true});
    await p.emulateMedia({media:'screen'});
  }
  await p.close();
}
await b.close();

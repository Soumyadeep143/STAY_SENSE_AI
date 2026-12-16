import {chromium} from 'playwright';
const URL='https://staysense-soumyadeep.vercel.app/#budget?d=udaipur&b=12000&t=2&n=3&o=bengaluru&s=total';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
for (const [w,h,name] of [[1440,1100,'share-1440'],[390,900,'share-390']]) {
  const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:1});
  await p.goto(URL,{waitUntil:'networkidle'});
  await p.waitForSelector('.budget-pin',{timeout:30000});
  await p.getByRole('button',{name:'Share this trip'}).click();
  await p.waitForSelector('.share-link',{timeout:10000});
  await p.locator('.trip-share').scrollIntoViewIfNeeded();
  await p.waitForTimeout(400);
  await p.screenshot({path:`/home/sandbox/shots/${name}.png`});
  console.log(name, await p.locator('.budget-pin').innerText(), '|', await p.locator('.share-link').inputValue());
  if(w===1440){
    await p.emulateMedia({media:'print'});
    await p.waitForTimeout(600);
    await p.screenshot({path:'/home/sandbox/shots/share-print-1440.png',fullPage:true});
    await p.emulateMedia({media:'screen'});
  }
  await p.close();
}
await b.close();

import {chromium} from 'playwright';
const B='https://staysense-soumyadeep.vercel.app';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
const errors=[];
for (const [w,h,tag] of [[1440,1100,'1440'],[390,900,'390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  p.on('pageerror',e=>errors.push(e.message.slice(0,140)));
  await p.goto(B+'/#explore',{waitUntil:'networkidle'});
  await p.waitForSelector('.budget-board .board-rows li',{timeout:25000});
  await p.waitForTimeout(600);
  await p.screenshot({path:`/home/sandbox/shots/board-${tag}.png`,fullPage:false});
  console.log(tag,'summary:',(await p.locator('.board-summary').innerText()).slice(0,150));
  console.log(tag,'groups:',await p.locator('.board-group').count(),'rows:',await p.locator('.board-rows li').count());
  console.log(tag,'first priced:',(await p.locator('.board-rows').first().locator('li').first().innerText()).replace(/\n/g,' · '));
  console.log(tag,'first partial:',(await p.locator('.board-rows').nth(1).locator('li').first().innerText()).replace(/\n/g,' · ').slice(0,160));
  await p.close();
}
console.log('errors',JSON.stringify(errors));
await b.close();

import {chromium} from 'playwright';
const B='https://staysense-soumyadeep.vercel.app';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
const errors=[];
for (const [w,h,tag] of [[1440,1000,'1440'],[390,900,'390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  p.on('pageerror',e=>errors.push(e.message.slice(0,120)));
  await p.goto(B+'/#explore',{waitUntil:'networkidle'});
  await p.getByLabel('Search a destination').fill('Jai');
  await p.waitForSelector('.explore-results li',{timeout:20000});
  await p.waitForTimeout(500);
  await p.screenshot({path:`/home/sandbox/shots/explore-${tag}.png`});
  console.log(tag,'rows',await p.locator('.explore-results li').count(),'|',(await p.locator('.explore-results li').first().innerText()).replace(/\n/g,' · '));
  await p.locator('.explore-results li').first().getByRole('button').click();
  await p.waitForTimeout(2500);
  console.log(tag,'after pick',p.url(),(await p.locator('.budget-pin').innerText()).replace(/\n/g,' ').slice(0,80));
  await p.goto(B+'/#history',{waitUntil:'networkidle'});
  await p.waitForTimeout(800);
  await p.screenshot({path:`/home/sandbox/shots/history-${tag}.png`});
  console.log(tag,'history',(await p.locator('.history-list').innerText()).replace(/\n+/g,' | ').slice(0,120));
  await p.close();
}
console.log('errors',JSON.stringify(errors));
await b.close();

import {chromium} from 'playwright';
const B='https://staysense-soumyadeep.vercel.app';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
const p=await b.newPage({viewport:{width:1440,height:1000}});
const errors=[]; p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
p.on('pageerror',e=>errors.push('pageerror: '+e.message));
await p.goto(B+'/#explore',{waitUntil:'networkidle'});
await p.waitForTimeout(800);
console.log('EXPLORE URL', p.url());
console.log('EXPLORE TEXT', (await p.locator('main, .workspace').first().innerText()).replace(/\n+/g,' | ').slice(0,700));
await p.screenshot({path:'/home/sandbox/shots/explore-1440.png'});
// find an input and search
const input=p.locator('input[type=search], input[type=text]').first();
console.log('input count', await p.locator('input[type=search], input[type=text]').count());
if(await input.count()){
  await input.fill('Jaipur');
  await input.press('Enter');
  await p.waitForTimeout(2500);
  console.log('AFTER SEARCH URL', p.url());
  console.log('AFTER SEARCH', (await p.locator('main, .workspace').first().innerText()).replace(/\n+/g,' | ').slice(0,900));
  await p.screenshot({path:'/home/sandbox/shots/explore-search-1440.png'});
}
await p.goto(B+'/#history',{waitUntil:'networkidle'});
await p.waitForTimeout(1200);
console.log('HISTORY', (await p.locator('main, .workspace').first().innerText()).replace(/\n+/g,' | ').slice(0,600));
await p.screenshot({path:'/home/sandbox/shots/history-1440.png'});
const first=p.locator('.history-list button').first();
if(await first.count()){ await first.click(); await p.waitForTimeout(2000); console.log('AFTER HISTORY CLICK URL',p.url()); }
console.log('ERRORS', JSON.stringify(errors.slice(0,6)));
await b.close();

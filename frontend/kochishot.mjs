import {chromium} from 'playwright';
const B='https://staysense-soumyadeep.vercel.app';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
for (const [w,h,tag] of [[1440,1050,'1440'],[390,900,'390']]) {
  const p=await b.newPage({viewport:{width:w,height:h}});
  await p.goto(B+'/#budget?d=kochi&b=20000&t=2&n=3',{waitUntil:'networkidle'});
  await p.waitForTimeout(1800);
  await p.screenshot({path:`/home/sandbox/shots/kochi-${tag}.png`});
  const imgs=await p.locator('img').count();
  console.log(tag,'imgs',imgs,'|',(await p.locator('.budget-pin').innerText()).replace(/\n/g,' ').slice(0,90));
  const credit=await p.locator('.credit').first().innerText().catch(()=>'none');
  console.log(tag,'credit:',credit.replace(/\n/g,' · ').slice(0,120));
  await p.close();
}
await b.close();

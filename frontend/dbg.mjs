import {chromium} from 'playwright';
const b=await chromium.launch({channel:'chrome',args:['--no-sandbox']});
const p=await b.newPage({viewport:{width:1440,height:1000}});
const net=[];
p.on('response',async r=>{if(r.url().includes('/plan/'))net.push(r.status()+' '+r.url().split('/api')[1]);});
p.on('requestfailed',r=>{if(r.url().includes('/plan/'))net.push('FAILED '+r.url());});
await p.goto('https://staysense-soumyadeep.vercel.app/#explore',{waitUntil:'networkidle'});
await p.waitForTimeout(2500);
console.log('net',JSON.stringify(net));
const probe=await p.evaluate(async()=>{
  const a=await fetch('/api/v1/travel/plan/destinations').then(r=>r.status);
  const b=await fetch('/api/v1/travel/plan/partials').then(r=>r.status);
  return {a,b};
});
console.log('probe',JSON.stringify(probe));
await b.close();

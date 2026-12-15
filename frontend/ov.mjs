import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const p = await b.newPage({viewport:{width:768,height:1100}});
await p.goto('https://staysense-soumyadeep.vercel.app/#budget', {waitUntil:'networkidle', timeout:60000});
await p.waitForTimeout(1500);
const out = await p.evaluate(()=>{
  const vw = document.documentElement.clientWidth;
  const bad=[];
  document.querySelectorAll('*').forEach(el=>{const r=el.getBoundingClientRect(); if(r.right>vw+0.5||r.left<-0.5) bad.push({tag:el.tagName, cls:(el.className||'').toString().slice(0,40), right:Math.round(r.right), left:Math.round(r.left), w:Math.round(r.width)});});
  return {vw, bad: bad.slice(0,12)};
});
console.log(JSON.stringify(out,null,1));
await b.close();

import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const p = await b.newPage({viewport:{width:768,height:1024}});
await p.goto('https://staysense-soumyadeep.vercel.app/', {waitUntil:'networkidle', timeout:60000});
await p.waitForTimeout(1500);
const out = await p.evaluate(()=>{
  const iw=innerWidth, res=[];
  document.querySelectorAll('body *').forEach(el=>{const r=el.getBoundingClientRect(); if(r.width>0&&r.right>iw+1) res.push({tag:el.tagName, cls:(el.className||'').toString().slice(0,36), right:Math.round(r.right), w:Math.round(r.width), txt:(el.textContent||'').trim().slice(0,24)});});
  return {doc:document.documentElement.scrollWidth, iw, n:res.length, top:res.slice(0,10)};
});
console.log(JSON.stringify(out,null,1));
await b.close();

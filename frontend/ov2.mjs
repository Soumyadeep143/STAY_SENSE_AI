import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [600,768,900]) {
const p = await b.newPage({viewport:{width:w,height:1024}});
await p.goto('https://staysense-soumyadeep.vercel.app/', {waitUntil:'networkidle', timeout:60000});
await p.waitForTimeout(1200);
const out = await p.evaluate(()=>{
  const iw=innerWidth;
  const bad=[...document.querySelectorAll('main :is(a,button,input,select,summary), header :is(a,button)')].filter(n=>{const r=n.getBoundingClientRect();return r.width>0&&r.height>0&&(r.left<-1||r.right>iw+1);}).map(n=>({t:(n.getAttribute('aria-label')||n.textContent||n.id||'').slice(0,40), right:Math.round(n.getBoundingClientRect().right)}));
  return {doc: document.documentElement.scrollWidth, iw, bad};
});
console.log(w, JSON.stringify(out));
await p.close();
}
await b.close();

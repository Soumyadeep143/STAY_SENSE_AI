import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const w of [1440,390]) {
  const p = await b.newPage({viewport:{width:w,height:1200}});
  await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'networkidle'});
  await p.waitForTimeout(2500);
  await p.fill('#ask-input','2 travellers, 3 days in Jaipur, 12000 rupees');
  await p.getByRole('button',{name:'Plan it'}).click();
  await p.waitForTimeout(4500);
  await p.screenshot({path:`/home/sandbox/shots/jp-${w}.png`});
  console.log(w, (await p.locator('.budget-pin').textContent().catch(()=>''))?.trim().slice(0,90), '| overflow', await p.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth));
  await p.close();
}
await b.close();

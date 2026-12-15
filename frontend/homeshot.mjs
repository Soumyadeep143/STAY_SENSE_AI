import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[1440,1000],[390,844]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  await p.goto('http://127.0.0.1:8000/#budget', {waitUntil:'networkidle'});
  await p.waitForTimeout(1200);
  await p.screenshot({path:`/home/sandbox/shots/final-home-${w}.png`});
  await p.close();
}
await b.close();

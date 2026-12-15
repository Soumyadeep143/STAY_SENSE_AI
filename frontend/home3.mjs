import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h] of [[390,844],[1440,1000]]) {
  const p = await b.newPage({viewport:{width:w,height:h}});
  await p.goto('http://127.0.0.1:4180/#budget', {waitUntil:'networkidle'});
  await p.waitForTimeout(1800);
  const block = p.locator('.home-cards-block').nth(1);
  await block.scrollIntoViewIfNeeded();
  await p.waitForTimeout(400);
  await block.screenshot({path:`/home/sandbox/shots/world-cards-${w}.png`});
  await p.close();
}
await b.close();

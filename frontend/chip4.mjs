import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
const p = await b.newPage({viewport:{width:1440,height:1000}});
await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'networkidle'});
await p.waitForTimeout(3000);
console.log(JSON.stringify(await p.evaluate(()=>{
  const cards=[...document.querySelectorAll('.home-card')];
  const c=cards[cards.length-1];
  const chip=c.querySelector('.chip');
  const cs=getComputedStyle(chip), ccs=getComputedStyle(c);
  return {cardDisplay:ccs.display, cardAlign:ccs.alignItems, chipDisplay:cs.display, chipAlignSelf:cs.alignSelf, chipWidth:chip.getBoundingClientRect().width, cardWidth:c.getBoundingClientRect().width, cls:chip.className, n:cards.length};
}),null,1));
await b.close();

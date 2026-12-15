import { chromium } from 'playwright';
const b = await chromium.launch({channel:'chrome', args:['--no-sandbox']});
for (const [w,h,name] of [[390,844,'price-390'],[1440,900,'price-1440']]) {
  const p = await b.newPage({ viewport:{width:w,height:h} });
  const errs=[]; p.on('pageerror',e=>errs.push(String(e).slice(0,120)));
  try {
    await p.goto('https://staysense-soumyadeep.vercel.app/#budget',{waitUntil:'domcontentloaded',timeout:45000});
    const sels = await p.$$('form select');
    if (sels.length>1){ await sels[0].selectOption('bengaluru').catch(()=>{}); await sels[1].selectOption('manali').catch(()=>{}); }
    await p.fill('form input[type=number]','5000');
    await p.click('form button[type=submit]');
    await p.waitForSelector('table tbody tr', {timeout:60000});
    const rows = await p.$$eval('table tbody tr', rs=>rs.slice(0,3).map(r=>r.innerText.replace(/\s+/g,' ')));
    const txt = await p.$eval('body', e=>e.innerText);
    const i = txt.indexOf('Published:');
    await p.screenshot({path:`/home/sandbox/shots/${name}.png`});
    console.log(name, JSON.stringify({rows, published: i>-1?txt.slice(i,i+70):'MISSING', errs}));
  } catch(e) { console.log(name,'ERR',String(e).slice(0,140)); }
  await p.close();
}
await b.close();

import {expect,test} from '@playwright/test';
const folder=process.env.STAYSENSE_SCREENSHOTS;

async function noOverflow(page){
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(await page.evaluate(()=>innerWidth));
}

async function runScenario(page){
  await page.goto('/#budget');
  await expect(page.getByRole('heading',{name:'Can you actually afford this trip?'})).toBeFocused();
  await page.getByRole('button',{name:'Check this trip'}).click();
}

for(const [width,height] of [[390,844],[1440,900]]){
  test(`${width}px: scenario A answers honestly`,async({page})=>{
    const failures=[];
    page.on('pageerror',e=>failures.push(e.message));
    page.on('console',e=>{if(e.type()==='error')failures.push(e.text());});
    page.on('response',r=>{if(r.status()>=400)failures.push(`${r.status()} ${r.url()}`);});
    await page.setViewportSize({width,height});
    await runScenario(page);
    await expect(page.getByRole('heading',{name:'Not feasible'})).toBeVisible();
    await expect(page.locator('.verdict')).toContainText('₹17,490');
    await expect(page.locator('.verdict')).toContainText('₹12,490');
    await expect(page.locator('.budget-alert')).toContainText('114 hours');
    await expect(page.getByRole('heading',{name:'Cost breakdown'})).toBeVisible();
    await expect(page.locator('.cost-table tbody tr')).toHaveCount(7);
    await expect(page.getByText('Dated listing').first()).toBeVisible();
    await expect(page.locator('.alt-list')).toContainText('Hampi');
    await expect(page.locator('.alt-list')).toContainText('Mysuru');
    await noOverflow(page);
    if(folder)await page.screenshot({path:`${folder}/budget-${width}.png`,fullPage:true,animations:'disabled'});
    expect(failures).toEqual([]);
  });
}

test('per-person budget is treated as a group budget',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('/#budget');
  await page.getByLabel('Budget (₹)').fill('2500');
  await page.getByLabel('Budget covers').selectOption('per_person');
  await page.getByRole('button',{name:'Check this trip'}).click();
  await expect(page.getByRole('heading',{name:'Not feasible'})).toBeVisible();
  await expect(page.locator('.verdict')).toContainText('₹5,000');
});

test('no destination named lists what the budget buys',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('/#budget');
  await page.getByLabel('Destination').selectOption('any');
  await page.getByRole('button',{name:'Check this trip'}).click();
  await expect(page.getByRole('heading',{name:'Destinations priced for the same budget'})).toBeVisible();
  await expect(page.locator('.alt-list li').first()).toContainText('Hampi');
});

test('a destination with missing data refuses to price it',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('/#budget');
  await page.getByLabel('Destination').selectOption('coorg');
  await page.getByRole('button',{name:'Check this trip'}).click();
  await expect(page.getByRole('heading',{name:'Not enough data to price this'})).toBeVisible();
  await expect(page.locator('.budget-results')).toContainText('no food');
});

import {expect,test} from '@playwright/test';
const sizes=[[320,568],[360,800],[375,812],[390,844],[430,932],[600,960],[768,1024],[1024,768],[1280,800],[1366,768],[1440,900],[1920,1080]];
async function fill(page,city='paris'){
  await page.getByRole('combobox',{name:'Destination',exact:true}).selectOption(city);
  await page.getByLabel('Check-in').fill('2027-02-10');
  await page.getByLabel('Check-out').fill('2027-02-12');
  await page.getByLabel('Total budget (USD)',{exact:true}).fill('650.13');
}
for(const [width,height] of sizes)test(`planner at ${width}×${height}`,async({page})=>{
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.setViewportSize({width,height});
  await page.goto('/#plan');await fill(page);
  await page.getByRole('button',{name:'Build itinerary'}).click();
  await expect(page.getByRole('heading',{name:'Paris itinerary'})).toBeVisible();
  const dd=await page.locator('.budget dd').allTextContents();
  const values=dd.map(s=>Number(s.replace(/[$,.]/g,'')));
  expect(values.slice(0,-1).reduce((a,b)=>a+b,0)).toBe(65013);expect(values.at(-1)).toBe(65013);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  expect(errors).toEqual([]);
  if(process.env.STAYSENSE_PLANNER_IMAGES&&[390,1366].includes(width)){
    await page.locator('.trip-result img').evaluateAll(imgs=>Promise.all(imgs.map(img=>{img.loading='eager';return img.decode().catch(()=>{});})));
    await page.getByRole('heading',{name:'Budget allocation'}).scrollIntoViewIfNeeded();
    await page.screenshot({path:`${process.env.STAYSENSE_PLANNER_IMAGES}/planner-${width}.png`,animations:'disabled'});
  }
});
test('shortfall, saved and shared trip, editing, reload and export',async({page,browser})=>{
  await page.setViewportSize({width:390,height:844});await page.goto('/#plan');await fill(page,'new-york');
  await page.getByLabel('Your nightly estimate',{exact:false}).fill('400');await page.getByRole('button',{name:'Build itinerary'}).click();
  await expect(page.getByRole('alert')).toContainText('$149.87');await expect(page.locator('.budget')).toHaveCount(0);
  await page.getByLabel('Your nightly estimate',{exact:false}).fill('100');await page.getByRole('button',{name:'Build itinerary'}).click();
  await expect(page.getByRole('heading',{name:'New York City itinerary'})).toBeVisible();
  const list=page.locator('.plan-day').first();
  const before=await list.locator('ol li strong').allTextContents();expect(before.length).toBe(3);
  await list.getByRole('button',{name:'Move earlier'}).nth(1).click();
  await expect(list.locator('ol li strong').first()).toHaveText(before[1]);
  await page.getByRole('button',{name:'Save trip',exact:true}).click();await expect(page.getByText('Trip saved on this device.')).toBeVisible();
  await page.reload();await expect(list.locator('ol li strong').first()).toHaveText(before[1]);
  await page.getByRole('button',{name:'Create share link'}).click();const share=await page.getByRole('textbox',{name:'Share link'}).inputValue();
  const c=await browser.newContext();const reader=await c.newPage();await reader.goto(share);
  await expect(reader.getByRole('heading',{name:'New York City itinerary'})).toBeVisible();
  await expect(reader.locator('.plan-day').first().locator('ol li strong').first()).toHaveText(before[1]);
  expect(await reader.evaluate(()=>Object.keys(localStorage))).toEqual([]);
  const download=page.waitForEvent('download');await page.getByRole('button',{name:'Export JSON'}).click();expect((await download).suggestedFilename()).toBe('staysense-itinerary.json');
  await page.getByRole('button',{name:'Open navigation'}).click();await expect(page.getByRole('link',{name:'My itinerary'})).toBeVisible();await expect(page.getByRole('link',{name:'Recent searches'})).toBeVisible();
  await c.close();
});


test('source coverage and lodging comparison distinguish unavailable fields from facts', async ({page})=>{
  await page.setViewportSize({width:390,height:844});await page.goto('/#plan');await fill(page);
  await expect(page.getByText('Hotels: 418 mapped, 75 with reusable photos')).toBeVisible();
  await page.getByRole('button',{name:'Compare lodging references'}).click();
  const cards=page.locator('.lodging-comparison article');await expect(cards).toHaveCount(3);
  await expect(cards.first()).toContainText('Not checked');await expect(cards.first()).toContainText('Cancellation');
  await expect(cards.first()).toContainText('Not sourced');
  const name=await cards.nth(1).locator('strong').innerText();
  await cards.nth(1).getByRole('button',{name:'Use this lodging reference'}).click();
  await page.getByRole('button',{name:'Build itinerary'}).click();
  const lodging=page.locator('.trip-result section').first();await expect(lodging).toContainText(name);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});


test('planner map plots the lodging reference and stops and degrades when tiles fail', async ({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.route('https://tile.openstreetmap.org/**',route=>route.abort());
  await page.goto('/#plan');await fill(page);
  await page.getByRole('button',{name:'Build itinerary'}).click();
  await page.getByRole('button',{name:'Show map on this page'}).click();
  const region=page.getByRole('region',{name:/Map of the lodging reference and itinerary stops in Paris/});
  await expect(region).toBeVisible();
  const markers=await region.locator('path.leaflet-interactive').count();
  expect(markers).toBeGreaterThan(3);
  await expect(page.getByText(/Map tiles couldn/)).toBeVisible({timeout:15000});
  await expect(page.getByRole('button',{name:'Hide map'})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

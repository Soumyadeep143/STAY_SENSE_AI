import {expect,test} from '@playwright/test';
const sizes=[[320,568],[360,800],[375,812],[390,844],[430,932],[600,960],[768,1024],[1024,768],[1280,800],[1366,768],[1440,900],[1920,1080],[2560,1440]];
const folder=process.env.STAYSENSE_SCREENSHOTS;
async function noOverflow(page){
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(await page.evaluate(()=>innerWidth));
  const bad=await page.locator('main :is(a,button,input,select,summary), header :is(a,button)').evaluateAll(nodes=>nodes.filter(n=>{
    const box=n.getBoundingClientRect();
    return box.width>0 && box.height>0 && (box.left < -1 || box.right > innerWidth+1);
  }).map(n=>n.getAttribute('aria-label') || n.textContent || n.id));
  expect(bad).toEqual([]);
}

for(const [width,height] of sizes){
  test(`${width}×${height}: explore, result and itinerary`,async({page})=>{
    const failures=[];
    page.on('pageerror',e=>failures.push(e.message));
    page.on('console',e=>{if(e.type()==='error')failures.push(e.text());});
    page.on('requestfailed',r=>{if(r.failure().errorText!=='net::ERR_ABORTED')failures.push(r.url());});
    page.on('response',r=>{if(r.status()>=400)failures.push(`${r.status()} ${r.url()}`);});
    await page.setViewportSize({width,height});
    await page.goto('/#catalog');
    await expect(page.getByRole('heading',{name:'Find your kind of stay.'})).toBeVisible();
    await expect(page.locator('.hero-photo img')).toBeVisible();
    await expect.poll(()=>page.locator('.hero-photo img').evaluate(img=>img.complete&&img.naturalWidth>0)).toBe(true);
    await noOverflow(page);
    if(folder)await page.screenshot({path:`${folder}/staysense-explore-${width}.png`,animations:'disabled'});
    const searchResponse=page.waitForResponse(r=>/\/api\/v1\/travel\/search\/advanced|\/catalog\/stays\.json/.test(r.url()));
    await page.getByRole('button',{name:'Explore Bangkok'}).click();
    expect((await searchResponse).status()).toEqual(200);
    await expect(page.getByRole('heading',{name:'Bangkok',exact:true})).toBeFocused();
    await expect(page.getByRole('heading',{name:/\d+ stays found/})).toBeVisible({timeout:30_000});
    await expect(page.getByText('Sample stay · Not bookable here').first()).toBeVisible();
    await expect(page.locator('time[datetime="2026-04-02T13:08:30Z"]')).toBeVisible();
    await noOverflow(page);
    if(folder&&[390,768,1366,1920].includes(width))await page.screenshot({path:`${folder}/staysense-results-${width}.png`,animations:'disabled'});
    if(width<660)await page.getByRole('button',{name:'Open navigation'}).click();
    await page.getByRole('link',{name:'My itinerary'}).click();
    await expect(page.getByRole('heading',{name:'My itinerary'})).toBeFocused();
    await noOverflow(page);
    expect(failures).toEqual([]);
  });
}

test('search validation, filters, compare, save, history and persistent timeline',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.emulateMedia({reducedMotion:'reduce'});
  await page.goto('/');
  // Tab only reaches the document when the page owns keyboard focus. After a test
  // that aborts tile requests and closes a map, the new page can come up unfocused,
  // which looks identical to a broken skip link. Wait for focus instead of assuming it.
  await page.bringToFront();
  await page.waitForFunction(()=>document.hasFocus(),{timeout:10_000});
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link',{name:'Skip to content'})).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('main')).toBeFocused();
  await page.goto('/#catalog');
  await page.getByRole('button',{name:'Find stays'}).click();
  await expect(page.getByRole('alert')).toContainText('Enter a destination');
  await page.getByLabel('DESTINATION',{exact:true}).fill('Bangkok');
  await page.getByRole('button',{name:'Find stays'}).click();
  await expect(page.getByRole('heading',{name:/\d+ stays found/})).toBeVisible({timeout:30_000});
  await expect(page.locator('.workspace')).toHaveCSS('animation-name','none');
  await page.getByText('Search filters',{exact:true}).click();
  await page.getByRole('spinbutton',{name:'Min. USD'}).fill('90');
  await page.getByRole('spinbutton',{name:'Max. USD'}).fill('30');
  await page.getByRole('button',{name:'Apply filters'}).click();
  await expect(page.getByRole('alert')).toContainText('Maximum price must');
  await page.getByRole('spinbutton',{name:'Min. USD'}).clear();
  await page.getByRole('spinbutton',{name:'Max. USD'}).fill('1');
  await page.getByRole('button',{name:'Apply filters'}).click();
  await expect(page.getByRole('heading',{name:'No stays match your filters'})).toBeVisible();
  await page.getByRole('button',{name:'Clear filters'}).click();
  await expect(page.getByRole('heading',{name:/\d+ stays found/})).toBeVisible();
  await page.getByRole('checkbox',{name:/^Compare /}).nth(0).check();
  await page.getByRole('checkbox',{name:/^Compare /}).nth(1).check();
  await expect(page.getByRole('region',{name:'Compare selected stays'}).locator('article')).toHaveCount(2);
  const first=page.locator('.stay-card').first();const name=await first.locator('h3').innerText();
  await first.getByRole('button',{name:`Save ${name}`}).click();
  await expect(page.getByRole('status').filter({hasText:'saved to Day 1'})).toBeVisible();
  await page.getByRole('button',{name:'Open navigation'}).click();
  await page.getByRole('link',{name:'My itinerary'}).click();
  await page.getByLabel('Stop name').fill('Morning at Wat Arun');
  await page.getByRole('button',{name:'Add to itinerary'}).click();
  await page.getByRole('button',{name:'Move Morning at Wat Arun earlier'}).click();
  await expect(page.locator('.day li h3').first()).toHaveText('Morning at Wat Arun');
  await page.reload();
  await expect(page.getByRole('heading',{name:'Morning at Wat Arun'})).toBeVisible();
  await expect(page.getByRole('heading',{name,exact:true})).toBeVisible();
  if(folder)await page.screenshot({path:`${folder}/staysense-itinerary-390.png`,animations:'disabled'});
  await page.getByRole('button',{name:`Remove ${name}`}).click();
  await expect(page.getByRole('heading',{name,exact:true})).toHaveCount(0);
  await page.getByRole('button',{name:'Open navigation'}).click();
  await page.getByRole('link',{name:'Recent searches'}).click();
  await expect(page.getByRole('button',{name:'Bangkok'})).toBeVisible();
  await page.getByRole('button',{name:'Clear search history'}).click();
  await expect(page.getByRole('heading',{name:'No recent searches'})).toBeVisible();
});

test('pending/error/retry and real interactive map controls',async({page})=>{
  await page.setViewportSize({width:1366,height:768});
  await page.goto('/#catalog');
  let release;
  const pending = new Promise(resolve=>release=resolve);
  let tries=0;
  const STANDALONE=Boolean(process.env.VITE_CATALOG_SNAPSHOT);
  const pattern=/\/api\/v1\/travel\/search\/advanced|\/catalog\/stays\.json/;
  await page.route(pattern,async r=>{if(++tries <= (STANDALONE ? 2 : 1)){await pending;return r.fulfill({status:503,body:'Unavailable'});}return r.continue();});
  await page.getByRole('button',{name:'Explore Bangkok'}).click();
  await expect(page.getByText('Searching the catalog…')).toBeVisible();
  release();
  await expect(page.getByRole('alert')).toContainText('Stays couldn’t load');
  await page.getByRole('button',{name:'Retry search'}).click();
  await expect(page.getByRole('heading',{name:/\d+ stays found/})).toBeVisible();
  await page.getByRole('button',{name:'Show interactive map'}).click();
  const map=page.getByRole('region',{name:'Interactive map of Bangkok'});
  await expect(map).toBeVisible();
  const tiles=map.locator('.leaflet-tile-loaded');
  await expect.poll(()=>tiles.count(),{timeout:15_000}).toBeGreaterThan(0);
  const before=(await tiles.first().getAttribute('src')).split('/').at(-3);
  await map.getByRole('button',{name:'Zoom in'}).click();
  await expect.poll(async()=>{const urls=await tiles.evaluateAll(imgs=>imgs.map(img=>img.src)); return urls.some(url=>Number(url.split('/').at(-3))===Number(before)+1);},{timeout:15_000}).toBe(true);
  await map.getByRole('button',{name:'Bangkok city reference point'}).click();
  await expect(map.getByText('Bangkok, Thailand (city reference point)')).toBeVisible();
  if(folder)await page.screenshot({path:`${folder}/staysense-map-1366.png`,animations:'disabled'});
  await page.getByRole('button',{name:'Hide map'}).click();
  await expect(map).toHaveCount(0);
});


test('touch at 320px, neighborhood retry and blocked map tile fallback', async({browser})=>{
  const context=await browser.newContext({viewport:{width:320,height:568},isMobile:true,hasTouch:true});
  const page=await context.newPage();
  await page.goto((process.env.STAYSENSE_TEST_URL || 'http://127.0.0.1:4180') + '/#catalog');
  await page.getByRole('button',{name:'Open navigation'}).tap();
  await expect(page.getByRole('link',{name:'My itinerary'})).toBeVisible();
  await page.getByRole('button',{name:'Close navigation'}).tap();
  await page.route('**/api/v1/travel/locations/areas?*', r=>r.fulfill({status:503}));
  await page.getByRole('button',{name:'Explore Bangkok'}).tap();
  await expect(page.getByRole('heading',{name:/\d+ stays found/})).toBeVisible({timeout:30_000});
  await page.getByText('Search filters',{exact:true}).tap();
  if(!process.env.VITE_CATALOG_SNAPSHOT){
    await expect(page.getByText('Neighborhoods are unavailable.')).toBeVisible();
    await page.unroute('**/api/v1/travel/locations/areas?*');
    await page.getByRole('button',{name:'Retry neighborhoods'}).tap();
  }
  await expect(page.getByLabel('Neighborhood')).toBeEnabled();
  await page.getByLabel('Neighborhood').selectOption({label:'Sukhumvit'});
  await page.getByRole('button',{name:'Apply filters'}).tap();
  await expect(page.getByRole('heading',{name:'1 stay found'})).toBeVisible();
  await page.route('https://tile.openstreetmap.org/**', r=>r.abort());
  await page.getByRole('button',{name:'Show interactive map'}).tap();
  await expect(page.getByText('Map tiles couldn’t load. Use the city map link below.')).toBeVisible({timeout:12_000});
  await expect(page.getByRole('link',{name:/Open city map/})).toHaveAttribute('href',/https:\/\/www.openstreetmap.org/);
  await noOverflow(page);
  if(folder)await page.screenshot({path:`${folder}/staysense-tile-fallback-320.png`,animations:'disabled'});
  await context.close();
});


test('HTTP 429 honors Retry-After without falling back to sample data from another source', async({page})=>{
  await page.goto('/#catalog');
  let calls=0;
  await page.route('**/api/v1/travel/search/advanced',async route=>{
    if(++calls===1)return route.fulfill({status:429,headers:{'Retry-After':'2'},body:'Rate limited'});
    return route.continue();
  });
  await page.getByRole('button',{name:'Explore Bangkok'}).click();
  const alert=page.getByRole('alert');
  await expect(alert).toContainText('The catalog is limiting requests');
  const retry=page.getByRole('button',{name:'Retry search'});
  await expect(retry).toBeDisabled();
  await expect(page.locator('.stay-card')).toHaveCount(0);
  expect(calls).toBe(1);
  await expect(retry).toBeEnabled({timeout:3800});
  expect(calls).toBe(1);
  await retry.click();
  await expect(page.getByRole('heading',{name:'3 stays found'})).toBeVisible();
  expect(calls).toBe(2);
});

test('live status never returns sample records or claims connectivity',async({request})=>{
  const r=await request.get('/api/v1/travel/live/status');
  expect(r.status()).toBe(503);
  expect(await r.json()).toMatchObject({code:'live_provider_not_configured',source:null});
  expect(await r.json()).not.toHaveProperty('hotels');
});


test('featured destination card is one full-size control, not a decorative icon', async ({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('/#catalog');
  const card=page.locator('.destination-card').first();
  await card.scrollIntoViewIfNeeded();
  const button=card.locator('button.stretched');
  await expect(button).toHaveAccessibleName(/^Explore /);
  const box=await button.boundingBox();
  const cardBox=await card.boundingBox();
  expect(box.width).toBeGreaterThan(44);
  expect(box.height).toBeGreaterThan(44);
  expect(Math.abs(box.width-cardBox.width)).toBeLessThan(4);
  expect(Math.abs(box.height-cardBox.height)).toBeLessThan(4);
  await page.mouse.click(cardBox.x+8,cardBox.y+8);
  await expect(page).toHaveURL(/#destination\//);
});

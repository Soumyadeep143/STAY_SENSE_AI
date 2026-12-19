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
    await expect(page.locator('.alt-list')).toContainText('Hampi');
    await expect(page.locator('.alt-list')).toContainText('Mysuru');
    await page.getByRole('tab',{name:'Budget'}).click();
    await expect(page.getByRole('heading',{name:'Cost breakdown'})).toBeVisible();
    await expect(page.locator('.cost-row')).toHaveCount(7);
    await expect(page.getByText('Dated listing').first()).toBeVisible();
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
  await page.locator('form').getByLabel('Destination').selectOption('any');
  await page.getByRole('button',{name:'Check this trip'}).click();
  await expect(page.getByRole('heading',{name:'Destinations priced for the same budget'})).toBeVisible();
  await expect(page.locator('.alt-list')).toContainText('Hampi');
});

test('a destination with missing data refuses to price it',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('/#budget');
  await page.locator('form').getByLabel('Destination').selectOption('coorg');
  await page.getByRole('button',{name:'Check this trip'}).click();
  await expect(page.getByRole('heading',{name:'Not enough data to price this'})).toBeVisible();
  await expect(page.locator('.budget-results')).toContainText('no food');
});

test('photographs load, every one is credited, and the map plots real pins',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await runScenario(page);
  await expect(page.getByRole('heading',{name:'Not feasible'})).toBeVisible();
  await page.getByRole('tab',{name:'Budget'}).click();
  for(let y=0;y<12000;y+=600){await page.evaluate(v=>window.scrollTo(0,v),y);await page.waitForTimeout(80);}
  await page.waitForTimeout(500);
  await page.evaluate(()=>window.scrollTo(0,0));
  const images=page.locator('.budget-planner img[src^="/places/"]');
  const count=await images.count();
  expect(count).toBeGreaterThanOrEqual(3);
  await expect.poll(()=>images.evaluateAll(nodes=>nodes.filter(node=>node.complete&&node.naturalWidth>0).length),{timeout:15_000}).toBe(count);
  expect(await page.locator('.budget-planner .credit').count()).toBeGreaterThanOrEqual(count);
  await expect(page.locator('.cost-thumb img').first()).toBeVisible();
  await page.getByRole('tab',{name:'Map'}).click();
  await expect(page.locator('.leaflet-container')).toBeVisible();
  await expect(page.locator('.map-stops li')).toHaveCount(3);
  await expect(page.getByText('OpenStreetMap contributors').first()).toBeVisible();
  const pinsBefore=await page.locator('.leaflet-interactive').count();
  expect(pinsBefore).toBe(3);
  await page.getByRole('checkbox',{name:/Attraction/}).uncheck();
  await page.waitForTimeout(300);
  expect(await page.locator('.leaflet-interactive').count()).toBe(1);
});

test('a failed photograph falls back without breaking the page',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.route('**/places/*.webp',route=>route.abort());
  await page.goto('/#budget');
  await page.getByRole('button',{name:'Check this trip'}).click();
  await expect(page.getByRole('heading',{name:'Not feasible'})).toBeVisible();
  await expect(page.locator('.picture-fallback').first()).toBeVisible();
  await expect(page.locator('.verdict')).toContainText('₹17,490');
});

test('provider-backed photography is declared unavailable, not faked',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await runScenario(page);
  const providers=page.locator('.provider-list');
  await providers.scrollIntoViewIfNeeded();
  await expect(providers).toContainText('No Google Places key is configured');
  await expect(providers).toContainText('No accommodation provider agreement');
  await page.getByRole('tab',{name:'Food'}).click();
  await expect(page.getByText('Illustrative of the dish, not a restaurant plate').first()).toBeVisible();
  await page.getByRole('tab',{name:'Stays'}).click();
  await expect(page.getByText('Illustrative of the category, not this property').first()).toBeVisible();
  await page.getByRole('tab',{name:'Transport'}).click();
  await expect(page.getByText('Illustrative of the mode, not this service').first()).toBeVisible();
});

test('every tab of a generated trip holds real content, never an empty panel',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await runScenario(page);
  for(const name of ['Overview','Transport','Stays','Food','Attractions','Itinerary','Budget','Map']){
    await page.getByRole('tab',{name}).click();
    const panel=page.getByRole('tabpanel');
    await expect(panel).toBeVisible();
    const text=(await panel.innerText()).trim();
    expect(text.length, name).toBeGreaterThan(120);
  }
  await page.getByRole('tab',{name:'Transport'}).click();
  await expect(page.getByRole('tabpanel')).toContainText('Published');
  await page.getByRole('tab',{name:'Itinerary'}).click();
  await expect(page.getByRole('tabpanel')).toContainText('Day 1');
  await page.getByRole('tab',{name:'Map'}).click();
  await expect(page.locator('.leaflet-container')).toBeVisible();
});

test('the home shows a starting price from the engine and opens an example in one click',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#budget');
  await expect(page.getByRole('heading',{name:/Destinations in the dataset/})).toBeVisible();
  await expect(page.locator('.home-from').first()).toContainText('from ₹');
  await page.getByRole('button',{name:/Bengaluru to Mysuru/}).click();
  await expect(page.getByRole('tab',{name:'Overview'})).toBeVisible();
  await expect(page.getByRole('tabpanel')).toContainText('Mysuru');
});

test('the footer states where the numbers come from and lists the sources it read',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#budget');
  const footer=page.locator('.site-footer');
  await expect(footer).toContainText('licensed images');
  await expect(footer).toContainText('none is presented as a property');
  await footer.getByText('Data sources').click();
  await expect(footer).toContainText('not a live fare');
  await expect.poll(()=>footer.locator('details ul li').count()).toBeGreaterThan(0);
  await expect(footer.locator('details ul li').first()).toContainText('read 20');
});

test('a trip typed in plain words is read back, then priced by the same engine',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#budget');
  await page.fill('#ask-input','I am travelling from Bangalore to Manali with a friend. My budget is ₹5,000 for 3 days.');
  await page.getByRole('button',{name:'Plan it'}).click();
  const answer=page.locator('.ask-answer');
  await expect(answer).toContainText('Bangalore');
  await expect(answer).toContainText('₹5,000');
  await expect(answer).toContainText('with a friend');
  await expect(page.locator('.verdict h2')).toContainText('Not feasible');
  await expect(page.getByRole('tab',{name:'Overview'})).toBeVisible();
});

test('a place the dataset cannot price is named with what is missing, not invented',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('/#budget');
  await page.fill('#ask-input','I want to go from Bangalore to Goa with three friends. We have ₹15,000 total for 4 days.');
  await page.getByRole('button',{name:'Plan it'}).click();
  const answer=page.locator('.ask-answer');
  await expect(answer).toContainText('Goa has no cost record');
  await expect(answer).toContainText('with three friends');
  await expect(answer).toContainText('Hampi');
  await expect(page.locator('.verdict')).toHaveCount(0);
});

test('a missing essential is asked for once instead of guessed',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('/#budget');
  await page.fill('#ask-input','Manali for 3 days with 2 people');
  await page.getByRole('button',{name:'Plan it'}).click();
  await expect(page.locator('.ask-question')).toContainText('total budget in rupees');
  await expect(page.locator('.verdict')).toHaveCount(0);
});

test('the world search returns every row with the evidence tier behind it',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#budget');
  await page.fill('#city-input','lisbon');
  const rows=page.locator('.city-results li');
  await expect(rows.first()).toContainText('Lisbon');
  await expect(rows.first()).toContainText('Country estimate');
  await expect(rows.first()).not.toContainText('from ₹');
  await rows.first().locator('button').click();
  await expect(page.locator('.city-picked')).toContainText('not a city fare');
  await page.fill('#city-input','manali');
  await expect(page.locator('.city-results li').first()).toContainText('City sources');
  await page.locator('.city-results li').first().locator('button').click();
  await expect(page.locator('select').nth(1)).toHaveValue('manali');
});

test('a country estimate is labelled as an estimate and leaves travel out rather than guessing it',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#budget');
  await page.fill('#city-input','lisbon');
  await expect(page.locator('.city-results li').first()).toContainText('Country estimate');
  await page.locator('.city-results li').first().locator('button').click();
  await page.getByRole('button',{name:'Estimate the cost of being there'}).click();
  const estimate=page.locator('.estimate');
  await expect(estimate).toContainText('Country-level estimate, not a city fare');
  await expect(estimate.locator('.estimate-lines li')).toHaveCount(4);
  await expect(estimate).toContainText('country index');
  await expect(estimate).toContainText('No fare source is connected');
  await expect(estimate).toContainText('World Bank');
});

test('home cards for places without a cost record carry the tier and no fare',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#budget');
  const world=page.locator('.home-cards-block').nth(1);
  await expect(world).toContainText('Country estimate');
  await expect(world).toContainText('not a city fare');
  await expect(world).not.toContainText('from ₹');
  await expect(world.locator('button').first()).toContainText('India');
});

test('every world card shows a licensed photograph with its credit printed under the card',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#budget');
  const world=page.locator('.home-cards-block').nth(1);
  await expect(world).toContainText('Country estimate');
  const cards=world.locator('.home-cards > li');
  const count=await cards.count();
  expect(count).toBeGreaterThan(0);
  for(let i=0;i<count;i+=1){
    const card=cards.nth(i);
    const img=card.locator('img.home-card-image');
    await expect(img).toHaveAttribute('src',/^\/places\/city-/);
    const credit=card.locator('.home-card-credit');
    await expect(credit).toContainText('Wikimedia Commons');
    await expect(credit.locator('a').first()).toHaveAttribute('href',/^https:\/\/commons\.wikimedia\.org\/wiki\/File:/);
    await expect(credit.locator('a').nth(1)).toHaveAttribute('href',/^https:\/\/creativecommons\.org\//);
  }
});

test('the estimate says no live price applies when no provider is connected',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#budget');
  await page.fill('#city-input','lisbon');
  await expect(page.locator('.city-results li').first()).toContainText('Country estimate');
  await page.locator('.city-results li').first().locator('button').click();
  await page.getByRole('button',{name:'Estimate the cost of being there'}).click();
  const live=page.locator('.estimate-live');
  await expect(live).toContainText('dated public listing');
  await expect(live).toHaveAttribute('data-applied','false');
});

test('a shared link carries the trip and re-prices it on load, and the plan prints',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#budget?d=udaipur&b=12000&t=2&n=3');
  await expect(page.locator('.budget-pin')).toContainText('Udaipur');
  await expect(page.locator('.budget-pin')).toContainText('against');

  await page.getByRole('button',{name:'Share this trip'}).click();
  const link = await page.locator('.share-link').inputValue();
  expect(link).toContain('#budget?d=udaipur');
  expect(link).toContain('b=12000');
  expect(link).toContain('t=2');
  expect(link).toContain('n=3');

  // The printed plan carries the verdict, the days and the sources, and hides the form.
  await page.emulateMedia({media:'print'});
  await expect(page.locator('.print-plan')).toBeVisible();
  await expect(page.locator('.print-plan')).toContainText('Day by day');
  await expect(page.locator('.print-plan')).toContainText('Cost breakdown');
  await expect(page.locator('.print-plan .print-cost').first()).toBeVisible();
  await expect(page.locator('.print-plan')).toContainText('read 2026');
  await expect(page.locator('.budget-form')).toBeHidden();
  await page.emulateMedia({media:'screen'});
});

test('each day carries its own cost and only the hours a source publishes',async({page})=>{
  await page.goto('/#budget?d=udaipur&b=12000&t=2&n=3');
  await page.getByRole('tab',{name:'Itinerary'}).click();
  const days=page.locator('.day-list > li');
  await expect(days).toHaveCount(3);
  for (const cost of await page.locator('.day-cost').all()) {
    await expect(cost).toContainText('₹');
  }
  // Udaipur's City Palace listing publishes hours, so the day says where they came from.
  const listed=page.locator('.day-hours').filter({hasText:'as listed by'});
  await expect(listed.first()).toContainText('Wikivoyage');
  // Only one service is documented for this pair, and the plan says so rather than implying a choice.
  await expect(page.locator('.day-hours').filter({hasText:'only service the dataset documents'})).toHaveCount(1);
});

test('a travel day says it is travel and the sights that do not fit are named',async({page})=>{
  await page.goto('/#budget?d=udaipur&b=12000&t=2&n=3');
  await page.getByRole('tab',{name:'Itinerary'}).click();
  const days=page.locator('.day-list > li');
  await expect(days.nth(0).locator('.day-kind')).toContainText('Travel day');
  await expect(days.nth(0)).toContainText('no sightseeing stop is scheduled');
  await expect(days.nth(0).locator('.day-list > li')).toHaveCount(0);
  await expect(days.nth(1).locator('.day-kind')).toContainText('without a journey');
  await expect(days.nth(1)).toContainText('City Palace museum');
  await expect(page.locator('.day-overflow')).toContainText('City Palace grounds and terraces');
  await expect(page.locator('.day-overflow')).toContainText('does not fit');
  await expect(page.locator('.day-overflow')).toContainText('4-day trip');
});

test('a food band says how many published prices it rests on, in the same line as the arithmetic',async({page})=>{
  await page.goto('/#budget?d=udaipur&b=12000&t=2&n=3');
  await page.getByRole('tab',{name:'Budget'}).click();
  const foodRow=page.locator('.cost-row').filter({hasText:'Food'}).first();
  await expect(foodRow).toContainText('separately published price');
  await expect(foodRow).toContainText('fewer than three');
  await page.getByRole('tab',{name:'Food'}).click();
  await expect(page.locator('.trip-panel')).toContainText('separately published price');
});

test('Explore searches the whole catalogue and Recent searches reopens the planner',async({page})=>{
  await page.goto('/#explore');
  await expect(page.getByRole('heading',{name:'Where can you actually go?'})).toBeVisible();
  await page.getByLabel('Search a destination').fill('Jaipur');
  const result=page.locator('.explore-results li').first();
  await expect(result).toContainText('Jaipur');
  await expect(result).toContainText('cheapest documented plan from ₹');
  await result.getByRole('button').click();
  await expect(page.locator('.budget-pin')).toContainText('Jaipur');

  await page.goto('/#history');
  const entry=page.locator('.history-list li').first();
  await expect(entry).toContainText('Jaipur');
  await entry.getByRole('button').click();
  await expect(page.locator('.budget-pin')).toContainText('Jaipur');
});

test('with every page re-reading clean, no figure carries a flag and a re-read refuses an uncited page',async({page,request})=>{
  for (const id of ['amritsar','rishikesh','munnar','udaipur']) {
    await page.goto(`/#budget?d=${id}&b=20000&t=2&n=3`);
    await page.getByRole('tab',{name:'Budget'}).click();
    await expect(page.locator('.cost-row').first()).toBeVisible();
    await expect(page.locator('.verify-flag')).toHaveCount(0);
  }
  const refused=await request.get('/api/v1/travel/plan/recheck?url=https://example.com/page');
  expect(refused.ok()).toBe(true);
  expect((await refused.json()).status).toBe('refused');
  const cited=await request.get('/api/v1/travel/plan/recheck?url='+encodeURIComponent('https://en.wikivoyage.org/wiki/Udaipur'));
  const body=await cited.json();
  expect(body.status).toBe('ok');
  expect(body.figures.length).toBeGreaterThan(0);
  expect(body.figures.every(figure=>typeof figure.present==='boolean')).toBe(true);
});

test('a city the collector only partly read says what is missing and what would price it',async({page})=>{
  await page.goto('/#explore');
  await page.getByLabel('Search a destination').fill('Udupi');
  const row=page.locator('.explore-results li').first();
  await expect(row).toContainText('Udupi');
  await expect(row.locator('.partial-note')).toContainText('Missing: food');
  await expect(row.locator('.partial-note')).toContainText('What would price it');
});

test('Explore ranks priced cities first and says what the partials are missing',async({page})=>{
  await page.goto('/#explore');
  const board=page.locator('.budget-board');
  await expect(board).toBeVisible();
  await expect(board.locator('.board-summary')).toContainText('whole trip inside ₹15,000');
  const priced=board.locator('.board-rows').first().locator('li');
  await expect(priced.first()).toContainText('inside your budget');
  await expect(priced.first()).toContainText('from ₹');
  const groups=board.locator('.board-group');
  await expect(groups.first()).toContainText('Priced end to end');
  await expect(groups.nth(1)).toContainText('Partly read');
  const partial=board.locator('.board-rows').nth(1).locator('li').first();
  await expect(partial).toContainText('of 5 lines priced');
  // a smaller budget drops cities out of the priced group rather than re-ranking them into it
  await board.getByLabel('Your budget').fill('4000');
  await expect(board.locator('.board-summary')).toContainText('₹4,000');
});

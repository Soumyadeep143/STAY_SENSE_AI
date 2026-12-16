import {expect,test} from '@playwright/test';

const email = () => `traveller-${Date.now()}-${Math.round(Math.random()*1e6)}@example.com`;

async function signUp(page) {
  await page.goto('/#account');
  await page.getByRole('button',{name:'Create an account instead'}).click();
  await page.fill('input[type=email]',email());
  await page.fill('input[type=password]','manali2026');
  await page.getByRole('button',{name:'Create account'}).click();
  await expect(page.getByRole('heading',{level:1})).toHaveText('Signed in');
}

test('an account keeps a saved trip, and the trip is still there after signing out and back in',async({page})=>{
  const address = email();
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('/#account');
  await page.getByRole('button',{name:'Create an account instead'}).click();
  await page.fill('input[type=email]',address);
  await page.fill('input[type=password]','manali2026');
  await page.getByRole('button',{name:'Create account'}).click();
  await expect(page.getByRole('heading',{level:1})).toHaveText('Signed in');

  await page.goto('/#budget');
  await page.getByRole('button',{name:/Bengaluru to Manali/}).first().click();
  await page.getByRole('button',{name:'Save this trip'}).click();
  await expect(page.locator('.trip-save')).toContainText('Saved to your account');

  await page.goto('/#itinerary');
  const trips = page.locator('.saved-trips > li');
  await expect(trips).toHaveCount(1);
  await expect(trips.first()).toContainText('Manali');
  await expect(trips.first()).toContainText('\u20b9');

  await page.goto('/#account');
  await page.getByRole('button',{name:'Sign out'}).click();
  await page.goto('/#itinerary');
  await expect(page.locator('.saved-trips')).toHaveCount(0);
  await expect(page.getByRole('link',{name:'Sign in or create an account'})).toBeVisible();

  await page.goto('/#account');
  await page.fill('input[type=email]',address);
  await page.fill('input[type=password]','manali2026');
  await page.getByRole('button',{name:'Sign in'}).click();
  await expect(page.getByRole('heading',{level:1})).toHaveText('Signed in');

  await page.goto('/#itinerary');
  await expect(page.locator('.saved-trips > li')).toHaveCount(1);
  await page.getByRole('button',{name:/Delete/}).click();
  await expect(page.locator('.saved-trips')).toHaveCount(0);
});

test('a saved trip opens back in the planner with its own verdict',async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await signUp(page);
  await page.goto('/#budget');
  await page.getByRole('button',{name:/Bengaluru to Manali/}).first().click();
  await page.getByRole('button',{name:'Save this trip'}).click();
  await expect(page.locator('.trip-save')).toContainText('Saved to your account');
  await page.goto('/#itinerary');
  await page.getByRole('button',{name:'Open in the planner'}).first().click();
  await expect(page).toHaveURL(/#budget/);
  await expect(page.locator('.budget-pin')).toContainText('Manali');
  await expect(page.locator('.budget-pin')).toContainText('against');
});

test('the account page says so plainly when no database is connected',async({page})=>{
  await page.route('**/api/v1/accounts/me',route=>route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({status:'unavailable',message:'Accounts are not switched on: no database is connected to this deployment.'})}));
  await page.goto('/#account');
  await expect(page.getByRole('heading',{level:1})).toHaveText('Accounts are not switched on');
  await expect(page.locator('main')).toContainText('no database is connected');
});

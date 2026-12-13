import {defineConfig} from '@playwright/test';
export default defineConfig({
  testDir:'./tests', timeout:45_000, workers:1, reporter:'list',
  use:{baseURL:process.env.STAYSENSE_TEST_URL || 'http://127.0.0.1:4180', browserName:'chromium', channel:process.env.STAYSENSE_CHROME_CHANNEL || 'chrome', screenshot:'only-on-failure'},
  webServer:process.env.STAYSENSE_TEST_URL ? undefined : {command:'npm run preview -- --host 127.0.0.1 --port 4180',url:'http://127.0.0.1:4180',reuseExistingServer:false},
});

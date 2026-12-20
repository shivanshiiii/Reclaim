import {defineConfig} from '@playwright/test'
export default defineConfig({testDir:'e2e',use:{baseURL:process.env.BASE_URL||'http://127.0.0.1:5173',headless:true,launchOptions:{executablePath:process.env.CHROMIUM_PATH||undefined,args:['--no-sandbox','--disable-dev-shm-usage']}},workers:1,timeout:45000})

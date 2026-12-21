import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'e2e',use:{baseURL:'http://127.0.0.1:5173',launchOptions:process.env.EDGE_PATH?{executablePath:process.env.EDGE_PATH}:{}},webServer:[{command:'node node_modules/vite/bin/vite.js --host 127.0.0.1',url:'http://127.0.0.1:5173',reuseExistingServer:true}]});

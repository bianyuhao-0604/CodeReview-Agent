import {defineConfig} from '@playwright/test';
const port = process.env.REVIEW_WEB_PORT || '5173';
const externalURL=process.env.REVIEW_SINGLE_PORT_URL;
const baseURL = externalURL || `http://127.0.0.1:${port}`;
export default defineConfig({
    testDir: 'e2e',
    use: {baseURL, launchOptions: process.env.EDGE_PATH ? {executablePath:process.env.EDGE_PATH} : {}},
    webServer: externalURL ? undefined : [{command: `node node_modules/vite/bin/vite.js --host 127.0.0.1 --port ${port} --strictPort`, url:baseURL, reuseExistingServer:!process.env.CI}],
});

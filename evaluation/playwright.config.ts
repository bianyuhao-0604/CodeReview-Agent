import {defineConfig} from "@playwright/test";
export default defineConfig({testDir:"/runner/browser",outputDir:"/tmp/playwright",use:{baseURL:"http://127.0.0.1:4173"},webServer:{command:"node /runner/node_modules/vite/bin/vite.js --host 127.0.0.1 --port 4173 --strictPort --config /runner/vite.config.ts",cwd:"/runner/work",url:"http://127.0.0.1:4173",reuseExistingServer:false}});


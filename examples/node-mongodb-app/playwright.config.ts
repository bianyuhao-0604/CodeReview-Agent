import {defineConfig} from "@playwright/test";
const externalURL=process.env.REVIEW_FULL_STACK_URL;
if(externalURL){
 const url=new URL(externalURL);
 if(url.protocol!=="http:"||!["localhost","127.0.0.1"].includes(url.hostname)||url.username||url.password||url.search||url.hash)throw Error("Use only a disposable local full-stack application");
}
const baseURL=externalURL||"http://127.0.0.1:4173";
export default defineConfig({testDir:"e2e",use:{baseURL,launchOptions:process.env.EDGE_PATH?{executablePath:process.env.EDGE_PATH}:{}},webServer:externalURL?undefined:{command:"node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 4173 --strictPort",url:baseURL,reuseExistingServer:false}});

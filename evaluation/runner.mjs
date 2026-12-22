import {cpSync,readFileSync} from "node:fs";
import {spawnSync} from "node:child_process";
for(const dir of ["client","server"])cpSync("/input/"+dir,"/runner/work/"+dir,{recursive:true});
cpSync("/runner/index.html","/runner/work/index.html");
const env={PATH:process.env.PATH,HOME:"/tmp",CI:"true",PLAYWRIGHT_BROWSERS_PATH:"/ms-playwright"};
const unit=spawnSync("node",["/runner/node_modules/vitest/vitest.mjs","run","--config=/runner/vitest.config.ts","/runner/acceptance/repair.test.ts","--reporter=json","--outputFile=/tmp/result.json"],{cwd:"/runner",encoding:"utf8",timeout:45000,env});
const browser=spawnSync("node",["/runner/node_modules/@playwright/test/cli.js","test","--config=/runner/playwright.config.ts","--reporter=json"],{cwd:"/runner",encoding:"utf8",timeout:60000,env:{...env,PLAYWRIGHT_JSON_OUTPUT_FILE:"/tmp/browser.json"}});
try{
 const report=JSON.parse(readFileSync("/tmp/result.json","utf8"));
 const e2e=JSON.parse(readFileSync("/tmp/browser.json","utf8"));
 const passed=(Number(report.numPassedTests)||0)+(Number(e2e.stats.expected)||0);
 const failed=(Number(report.numFailedTests)||0)+(Number(e2e.stats.unexpected)||0);
 const success=unit.status===0&&browser.status===0&&passed===6&&failed===0;
 console.log(JSON.stringify({status:success?"passed":"failed",passed,failed,message:success?"All six unit and browser acceptance checks passed":"Acceptance checks failed; review task requirements and patch"}));process.exitCode=success?0:1;
}catch{console.log(JSON.stringify({status:"failed",passed:0,failed:0,message:"Tests could not compile or execute"}));process.exitCode=1;}


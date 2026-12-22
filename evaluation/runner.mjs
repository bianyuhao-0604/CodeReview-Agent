import {cpSync,readFileSync} from "node:fs";
import {spawnSync} from "node:child_process";
for(const dir of ["client","server"])cpSync("/input/"+dir,"/runner/work/"+dir,{recursive:true});
cpSync("/runner/index.html","/runner/work/index.html");
const env={PATH:process.env.PATH,HOME:"/tmp",CI:"true",PLAYWRIGHT_BROWSERS_PATH:"/ms-playwright"};
const unit=spawnSync("node",["/runner/node_modules/vitest/vitest.mjs","run","--config=/runner/vitest.config.ts","--reporter=json","--outputFile=/tmp/result.json"],{cwd:"/runner",encoding:"utf8",timeout:65000,env});
const browser=spawnSync("node",["/runner/node_modules/@playwright/test/cli.js","test","--config=/runner/playwright.config.ts","--reporter=json"],{cwd:"/runner",encoding:"utf8",timeout:70000,env:{...env,PLAYWRIGHT_JSON_OUTPUT_FILE:"/tmp/browser.json"}});
try{
 const report=JSON.parse(readFileSync("/tmp/result.json","utf8"));
 const e2e=JSON.parse(readFileSync("/tmp/browser.json","utf8"));
 const passed=Number(report.numPassedTests)+Number(e2e.stats.expected);
 const failed=Number(report.numFailedTests)+Number(e2e.stats.unexpected);
 const failures=report.testResults.flatMap(r=>(r.assertionResults||[]).filter(a=>a.status==="failed").map(a=>String(a.title).slice(0,180)));
 function browserFailures(suites){for(const suite of suites){for(const spec of suite.specs||[]){if(spec.tests.some(t=>t.status==="unexpected"))failures.push(String(spec.title).slice(0,180))}browserFailures(suite.suites||[])}}
 browserFailures(e2e.suites||[]);
 let database_observation=null;try{const observation=JSON.parse(readFileSync("/tmp/database-observation.json","utf8"));database_observation={task_count:Number(observation.task_count),todo_count:Number(observation.todo_count),doing_count:Number(observation.doing_count)}}catch{}
 const success=unit.status===0&&browser.status===0&&passed===25&&failed===0;
 console.log(JSON.stringify({status:success?"passed":"failed",passed,failed,failures:failures.slice(0,40),database_observation,message:success?"All 25 unit, MongoDB and browser acceptance checks passed":"Acceptance or regression checks failed"}));process.exitCode=success?0:1;
}catch{console.log(JSON.stringify({status:"failed",passed:0,failed:0,message:"Tests could not compile or execute",failures:[]}));process.exitCode=1;}




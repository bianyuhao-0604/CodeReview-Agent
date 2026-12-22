/**
 * Validate only trusted, version-controlled baseline and fixed defect injections.
 * Never consumes a model patch or uploaded project.
 */
import {cpSync,existsSync,mkdirSync,readFileSync,readdirSync,writeFileSync} from "node:fs";
import {spawnSync} from "node:child_process";
import {dirname,join,resolve} from "node:path";
import {fileURLToPath} from "node:url";
const root=resolve(dirname(fileURLToPath(import.meta.url)),"..");
const app=join(root,"examples/node-mongodb-app");
const out=join(app,"data","trusted-fixtures-"+Date.now());
const unitSource=readFileSync(join(root,"evaluation/acceptance/repair.test.ts"),"utf8");
const browserSource=readFileSync(join(root,"evaluation/browser/repair.spec.ts"),"utf8");
const names=(source)=>[...source.matchAll(/test\("([^"]+)"/g)].map(m=>m[1]);
const units=names(unitSource),browsers=names(browserSource);
const escape=s=>s.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
function create(scenario){
 const folder=join(out,scenario?.id||"baseline"),work=join(folder,"work");
 mkdirSync(work,{recursive:true});
 for(const part of ["client","server"])cpSync(join(app,part),join(work,part),{recursive:true});
 cpSync(join(app,"index.html"),join(work,"index.html"));
 for(const injection of scenario?[scenario,...(scenario.extra_injections||[])]:[]){
  if(!/^(client|server)\/src\/[A-Za-z0-9_./-]+\.(ts|tsx|css)$/.test(injection.path)||injection.path.split("/").includes(".."))throw Error("Invalid trusted fixture");
  const file=join(work,injection.path),text=readFileSync(file,"utf8");
  if(text.split(injection.old).length!==2)throw Error("Fixture mismatch: "+scenario.id);
  writeFileSync(file,text.replace(injection.old,injection.defect));
 }
 mkdirSync(join(folder,"acceptance"));mkdirSync(join(folder,"browser"));
 writeFileSync(join(folder,"acceptance","repair.test.ts"),unitSource);
 writeFileSync(join(folder,"browser","repair.spec.ts"),browserSource);
 writeFileSync(join(folder,"vitest.config.ts"),'import {defineConfig} from "vitest/config"; export default defineConfig({test:{include:["acceptance/**/*.test.ts"]}});');
 writeFileSync(join(folder,"playwright.config.ts"),'import {defineConfig} from "@playwright/test"; export default defineConfig({testDir:"browser",use:{baseURL:"http://127.0.0.1:4177",launchOptions:process.env.EDGE_PATH?{executablePath:process.env.EDGE_PATH}:{}},webServer:{command:'+JSON.stringify("node "+JSON.stringify(join(app,"node_modules/vite/bin/vite.js"))+" --host 127.0.0.1 --port 4177 --strictPort")+',cwd:"work",url:"http://127.0.0.1:4177",reuseExistingServer:false}});');
 return folder;
}
function execute(folder,unitNames,browserNames){
 const results=[];
 if(unitNames.length){
  const filename=join(folder,"unit.json");
  const process=spawnSync("node",[join(app,"node_modules/vitest/vitest.mjs"),"run","--config",join(folder,"vitest.config.ts"),"--reporter=json","--outputFile",filename,"-t",unitNames.map(escape).join("|")],{cwd:folder,timeout:60000,encoding:"utf8"});
  if(existsSync(filename)){
   const r=JSON.parse(readFileSync(filename,"utf8"));
   for(const file of r.testResults||[])for(const t of file.assertionResults||[])if(unitNames.includes(t.title))results.push({name:t.title,status:t.status});
  }else results.push({name:"unit runner",status:"blocked",exit:process.status});
 }
 if(browserNames.length){
  const filename=join(folder,"browser.json");
  const process=spawnSync("node",[join(app,"node_modules/@playwright/test/cli.js"),"test","--config",join(folder,"playwright.config.ts"),"--reporter=json","--grep",browserNames.map(escape).join("|")],{cwd:folder,timeout:75000,encoding:"utf8",env:{...globalThis.process.env,PLAYWRIGHT_JSON_OUTPUT_FILE:filename}});
  if(existsSync(filename)){
   const r=JSON.parse(readFileSync(filename,"utf8"));
   function visit(suites){for(const suite of suites||[]){for(const spec of suite.specs||[])if(browserNames.includes(spec.title))results.push({name:spec.title,status:spec.tests.every(t=>t.status==="expected")?"passed":"failed"});visit(suite.suites)}}
   visit(r.suites);
  }else results.push({name:"browser runner",status:"blocked",exit:process.status});
 }
 return results;
}
const baseline=execute(create(null),units,browsers);
const rows=[];
for(const category of readdirSync(join(root,"evaluation/scenarios"))){
 for(const file of readdirSync(join(root,"evaluation/scenarios",category)).filter(f=>f.endsWith(".json"))){
  const s=JSON.parse(readFileSync(join(root,"evaluation/scenarios",category,file),"utf8"));
  const expected=s.acceptance_tests||[];
  const u=expected.filter(x=>units.includes(x)&&x!=="unauthenticated access"),b=expected.filter(x=>browsers.includes(x));
  const tests=execute(create(s),u,b);
  const detected=tests.some(t=>t.status==="failed"&&baseline.some(t0=>t0.name===t.name&&t0.status==="passed"));
  rows.push({id:s.id,category:s.category,status:detected?"expected_failure":u.length+b.length?"not_detected":"blocked_mongo",tests});
  console.log(s.id,rows.at(-1).status);
 }
}
const report={scope:"Trusted baseline and fixed fixtures only; no model patches executed",baseline,rows};
const destination=join(root,"data","trusted-fixtures.json");
writeFileSync(destination,JSON.stringify(report,null,2));
console.log("Report:",destination);


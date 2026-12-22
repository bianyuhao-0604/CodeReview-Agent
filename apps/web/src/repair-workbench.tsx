import {useEffect,useState} from "react";

type Project={id:string;name:string};
type Scenario={id:string;category:string;task:string};
type TestResult={status:string;passed:number;failed:number;message:string;failures?:string[];regression_failed?:number|null;infrastructure_retries?:number;infrastructure_retry_reason?:string|null};
type Evidence={file_path:string;symbol:string;start_line:number;end_line:number;snippet:string;retrieval_methods:string[]};
type Repair={id:string;scenario:string;project_id?:string;strategy:string;provider:string;model:string;state:string;task:string;events:{event_id:number;agent:string;tool:string;summary:string;timestamp:number}[];patch:string;tests:TestResult[];baseline_test?:TestResult;baseline_expected_failure?:boolean;retrieval_evidence?:Evidence[];metrics:Record<string,number>;error?:string};
type Evaluation={id:string;conditions:Record<string,string|number|null>;rows:Record<string,string>[]};
type Batch={state:string;phase:string;completed:number;total:number;message?:string;model?:string;last_state?:string};
const base="/api/v1";
const terminal=["completed","verified","blocked","failed","cancelled"];
const strategies=[["direct","Baseline 1 · Direct"],["rag","Baseline 2 · RAG"],["react","Baseline 3 · ReAct"],["multi","Proposed · Multi-Agent RAG ReAct"]];
const agents=["Planner","Retrieval","Diagnosis","Repair","Test","Verifier","Reporter"];
async function request<T>(path:string,method="GET",body?:unknown):Promise<T>{
 const response=await fetch(base+path,{method,headers:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body)});
 const data=await response.json();
 if(!response.ok)throw Error(data.message||"请求失败");
 return data;
}
function TestDetails({title,result}:{title:string;result:TestResult}){
 return <div className="test-detail"><strong>{title} · {result.status}</strong><p>{result.passed} passed / {result.failed} failed · {result.message}</p>{result.failures?.length?<ul>{result.failures.map((failure,i)=><li key={i}>{failure}</li>)}</ul>:null}{result.regression_failed!=null&&<small>新增失败 {result.regression_failed}</small>}{!!result.infrastructure_retries&&<p>隔离环境重试 {result.infrastructure_retries} 次 · {result.infrastructure_retry_reason}</p>}</div>
}
function EvaluationChart({reports}:{reports:Evaluation[]}){
 const [selected,setSelected]=useState("");
 const report=reports.find(item=>item.id===selected)||reports[0];
 if(!report)return <p className="empty">暂无已保存的实验报告</p>;
 const rate=(v?:string)=>v===""||v==null?"N/A":(Number(v)*100).toFixed(1)+"%";
 return <div className="eval-chart"><label>实验批次<select value={report.id} onChange={e=>setSelected(e.target.value)}>{reports.map(r=><option key={r.id} value={r.id}>{r.id}</option>)}</select></label><p className="subtitle">{String(report.conditions.model)} · Token {String(report.conditions.token_budget??"N/A")} · 时间 {String(report.conditions.time_budget??"N/A")}s · 输出上限 {String(report.conditions.max_output_tokens??"N/A")}</p>
 <div className="chart-legend"><span className="verified">Verified</span><span className="failed">Failed</span><span className="blocked">Blocked</span><span className="cancelled">Cancelled</span></div>
 {report.rows.map(row=><div key={row.strategy} className="chart-row"><strong>{row.strategy}</strong><div className="chart-bar">{["verified","failed","blocked","cancelled"].map(k=><span key={k} className={k} style={{width:(Number(row[k]||0)/Math.max(1,Number(row.runs))*100)+"%"}} title={k+" "+(row[k]||0)}>{Number(row[k])||""}</span>)}</div><small>{row.runs} 次</small></div>)}
 <div className="eval-scroll"><table className="experiment-table"><thead><tr><th>策略</th><th>全量验证率</th><th>已执行成功率</th><th>测试通过</th><th>测试执行率</th><th>回归率</th><th>秒</th><th>Token</th><th>工具</th><th>迭代</th><th>环境重试</th></tr></thead><tbody>{report.rows.map(r=><tr key={r.strategy}><td>{r.strategy}</td><td>{rate(r.verification_rate)}</td><td>{rate(r.success_rate)}</td><td>{rate(r.test_pass_rate)}</td><td>{rate(r.test_execution_rate)}</td><td>{rate(r.regression_rate)}</td><td>{r.mean_seconds}</td><td>{r.reported_tokens||"N/A"}</td><td>{r.mean_tool_calls||"N/A"}</td><td>{r.mean_iterations}</td></tr>)}</tbody></table></div>
 </div>
}
export function RepairWorkbench(){
 const [scenarios,setScenarios]=useState<Scenario[]>([]);
 const [projects,setProjects]=useState<Project[]>([]);
 const [chosen,setChosen]=useState(""),[task,setTask]=useState(""),[strategy,setStrategy]=useState("multi");
 const [source,setSource]=useState("benchmark"),[projectId,setProjectId]=useState("");
 const [run,setRun]=useState<Repair|null>(null),[history,setHistory]=useState<Repair[]>([]),[reports,setReports]=useState<Evaluation[]>([]);
 const [batch,setBatch]=useState<Batch|null>(null);
 const [error,setError]=useState(""),[busy,setBusy]=useState(false);
 const [iterations,setIterations]=useState(3),[budget,setBudget]=useState(60000),[timeBudget,setTimeBudget]=useState(900);
 const active=!!run&&!terminal.includes(run.state);
 const grouped=["ui","database","security","logic","uploaded"].map(category=>{
  const rows=history.filter(r=>(scenarios.find(s=>s.id===r.scenario)?.category||"uploaded")===category);
  return {category,total:rows.length,verified:rows.filter(r=>r.state==="verified").length,failed:rows.filter(r=>r.state==="failed").length,blocked:rows.filter(r=>r.state==="blocked").length}
 });
 async function load(){setHistory(await request<Repair[]>("/repairs"))}
 async function action(fn:()=>Promise<void>){setBusy(true);setError("");try{await fn()}catch(err){setError(String(err))}finally{setBusy(false)}}
 useEffect(()=>{void action(async()=>{
  const [catalog,uploaded,records]=await Promise.all([request<Scenario[]>("/benchmarks"),request<Project[]>("/projects"),request<Repair[]>("/repairs")]);
  setScenarios(catalog);setProjects(uploaded);setHistory(records);
  if(catalog[0]){setChosen(catalog[0].id);setTask(catalog[0].task)}
  setReports(await request<Evaluation[]>("/repair-evaluations"));
  setBatch(await request<Batch>("/repair-evaluation-batch"));
 })},[]);
 useEffect(()=>{
  if(batch?.state!=="running")return;
  const timer=setInterval(()=>void request<Batch>("/repair-evaluation-batch").then(async value=>{setBatch(value);if(value.state!=="running"||value.phase!==batch.phase)setReports(await request<Evaluation[]>("/repair-evaluations"))}).catch(e=>setError(String(e))),2000);
  return()=>clearInterval(timer);
 },[batch?.state,batch?.phase]);
 useEffect(()=>{
  if(!run||!active)return;
  const id=run.id;let disposed=false;
  const refresh=()=>request<Repair>("/repairs/"+id).then(value=>{if(!disposed)setRun(value)}).catch(e=>{if(!disposed)setError(String(e))});
  const stream=new EventSource(base+"/repairs/"+id+"/events");stream.onmessage=()=>void refresh();
  const timer=setInterval(refresh,1000);
  return()=>{disposed=true;stream.close();clearInterval(timer)}
 },[run?.id,active]);
 useEffect(()=>{if(run&&!active)void load().catch(e=>setError(String(e)))},[run?.id,active]);
 async function start(){
  const result=await request<{id:string}>("/repairs","POST",{scenario:source==="benchmark"?chosen:"",project_id:source==="uploaded"?projectId:null,task,strategy,max_iterations:iterations,token_budget:budget,time_budget:timeBudget});
  setRun(await request<Repair>("/repairs/"+result.id));
  await load();
 }
 return <main className="home repair-home"><h1>自动修复实验工作台</h1><p className="subtitle">选择缺陷场景或上传项目，在隔离副本中修复并验证。</p>
 {error&&<p className="error" role="alert">{error}</p>}
 <div className="home-grid"><section className="card"><h2>修复任务</h2>
 <label>修复来源<select value={source} onChange={e=>{setSource(e.target.value);setTask(e.target.value==="benchmark"?(scenarios.find(s=>s.id===chosen)?.task||""):"")}}><option value="benchmark">Benchmark</option><option value="uploaded">已上传项目</option></select></label>
 {source==="uploaded"?<><label>选择已上传项目<select value={projectId} onChange={e=>setProjectId(e.target.value)}><option value="">选择项目</option>{projects.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label><p>受控测试支持纯 Python 标准库 unittest。其他项目可以生成补丁，测试将标记阻塞。</p></>:<label>Benchmark 场景<select value={chosen} onChange={e=>{setChosen(e.target.value);setTask(scenarios.find(s=>s.id===e.target.value)?.task||"")}}>{["ui","database","security","logic"].map(cat=><optgroup key={cat} label={cat}>{scenarios.filter(s=>s.category===cat).map(s=><option key={s.id} value={s.id}>{s.id}</option>)}</optgroup>)}</select></label>}
 <label>修复需求<textarea rows={4} value={task} onChange={e=>setTask(e.target.value)}/></label>
 <label>实验策略<select value={strategy} onChange={e=>setStrategy(e.target.value)}>{strategies.map(([id,label])=><option key={id} value={id}>{label}</option>)}</select></label>
 <div className="repair-limits"><label>最大迭代次数<input type="number" min={1} max={5} value={iterations} onChange={e=>setIterations(+e.target.value)}/></label><label>Token 预算<input type="number" min={2048} max={100000} value={budget} onChange={e=>setBudget(+e.target.value)}/></label><label>时间预算（秒）<input type="number" min={30} max={900} value={timeBudget} onChange={e=>setTimeBudget(+e.target.value)}/></label></div>
 {active?<button onClick={()=>void action(async()=>{setRun(await request<Repair>("/repairs/"+run!.id+"/cancel","POST"));await load()})}>取消任务</button>:<button className="primary" disabled={busy||batch?.state==="running"||!(source==="benchmark"?chosen:projectId&&task.trim())} onClick={()=>void action(start)}>开始修复</button>}
 <h3>真实模型对比实验</h3><p className="subtitle">使用当前模型设置。先执行所选场景的四种策略，全部验证通过后继续 80 次完整实验。</p>
 {batch?.state==="running"?<button onClick={()=>void action(async()=>setBatch(await request<Batch>("/repair-evaluation-batch/cancel","POST")))}>取消对比实验</button>:<button disabled={busy||active||!chosen} onClick={()=>void action(async()=>setBatch(await request<Batch>("/repair-evaluation-batch?scenario="+encodeURIComponent(chosen),"POST")))}>开始真实模型对比实验</button>}
 {batch&&batch.state!=="idle"&&<p role="status">{batch.model} · {batch.phase} · {batch.completed}/{batch.total} · {batch.state} {batch.last_state} {batch.message}</p>}
 <h3>工作台场景汇总</h3><table className="experiment-table"><thead><tr><th>类别</th><th>运行</th><th>验证</th><th>失败</th><th>阻塞</th></tr></thead><tbody>{grouped.map(s=><tr key={s.category}><td>{s.category}</td><td>{s.total}</td><td>{s.verified}</td><td>{s.failed}</td><td>{s.blocked}</td></tr>)}</tbody></table>
 <h3>已保存的实验对比</h3><EvaluationChart reports={reports}/>
 <h3>历史实验</h3>{history.map(r=><button key={r.id} className="file" onClick={()=>void action(async()=>setRun(await request<Repair>("/repairs/"+r.id)))}>{r.scenario} · {r.strategy} · {r.state}</button>)}
 </section><section className="card"><h2>执行结果</h2>{run?<><span className="badge">{run.state}</span> <span className="badge">{run.provider==="mock"?"Demo / Mock":run.model}</span><p>{run.error}</p>
 <div className="languages">{Object.entries(run.metrics).filter(([k])=>k!=="usage_calls").map(([k,v])=><span key={k}>{k}: {k==="tokens"&&!run.metrics.usage_calls?"N/A":v}</span>)}</div>
 <h3>智能体执行状态</h3><div className="agent-progress">{agents.map(agent=>{const events=run.events.filter(e=>e.agent===agent);const elapsed=events.length>1?Math.max(0,events.at(-1)!.timestamp-events[0].timestamp).toFixed(2):null;return <span key={agent} className={events.length?"seen":""}>{agent} · {events.length?events.length+" 事件":"待执行"}{elapsed?" · "+elapsed+"s":""}</span>})}</div>
 <h3>智能体及工具时间线</h3>{run.events.map(e=><div className="event" key={e.event_id}><strong>{e.agent} · {e.tool}</strong><p>{e.summary}</p></div>)}
 <h3>检索证据</h3>{run.retrieval_evidence?.length?run.retrieval_evidence.map((e,i)=><details key={i}><summary>{e.file_path}:{e.start_line}–{e.end_line} · {e.symbol}</summary><small>{e.retrieval_methods.join(" + ")}</small><pre className="repair-diff">{e.snippet}</pre></details>):<p className="empty">暂无检索证据</p>}
 <h3>测试结果</h3>{run.baseline_test&&<TestDetails title="初始缺陷" result={run.baseline_test}/>} {run.tests.map((t,i)=><TestDetails key={i} title={"迭代 "+(i+1)} result={t}/>)}
 <h3>统一 Diff</h3><pre aria-label="修复补丁" className="repair-diff">{run.patch?run.patch.split("\n").map((line,i)=><span key={i} className={line.startsWith("+")?"diff-add":line.startsWith("-")?"diff-remove":""}>{line}{"\n"}</span>):"暂无补丁"}</pre>
 <div className="toolbar"><a href={base+"/repairs/"+run.id+"/export?format=diff"}>下载补丁</a><a href={base+"/repairs/"+run.id+"/export"}>下载修复报告</a></div>
 </>:<p className="empty">选择场景启动修复。</p>}</section></div></main>
}



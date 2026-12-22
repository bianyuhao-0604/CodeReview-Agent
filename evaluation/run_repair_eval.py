"""Run all strategies against the same scenario set. Blocked runs remain blocked."""
import asyncio
import csv
import json
import os
from pathlib import Path

from code_review_agent.contracts import ModelSettings
from code_review_agent.repair import RepairEngine, RepairRequest, STRATEGIES, scenarios
from code_review_agent.storage import Repository

async def main():
    root=Path(__file__).resolve().parents[1]
    provider=os.environ.get("REVIEW_PROVIDER","mock")
    settings=ModelSettings(provider=provider,base_url=os.environ.get("REVIEW_BASE_URL","https://api.openai.com/v1"),model=os.environ.get("REVIEW_MODEL","mock-v1"),api_key=os.environ.get("REVIEW_API_KEY",""))
    engine=RepairEngine(Repository(":memory:"))
    results=[]
    for scenario in scenarios():
        for strategy in STRATEGIES:
            rid=engine.start(RepairRequest(scenario=scenario,strategy=strategy,token_budget=100000),settings)
            await engine.tasks[rid]
            results.append(engine.get(rid))
    output=root/"data/repair-evaluation"
    output.mkdir(parents=True,exist_ok=True)
    (output/"results.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf-8")
    rows=[]
    for strategy in STRATEGIES:
        runs=[r for r in results if r["strategy"]==strategy]
        eligible=[r for r in runs if r["state"] in ("completed","failed") and r["tests"] and r["tests"][-1]["status"]!="blocked"]
        rows.append({"strategy":strategy,"runs":len(runs),"verified_runs":len(eligible),"blocked":sum(r["state"]=="blocked" for r in runs),"success_rate":sum(r["state"]=="completed" for r in eligible)/len(eligible) if eligible else None,"test_pass_rate":sum(r["tests"][-1]["passed"] for r in eligible)/max(1,sum(r["tests"][-1]["passed"]+r["tests"][-1]["failed"] for r in eligible)) if eligible else None,"mean_seconds":sum(r["metrics"]["seconds"] for r in runs)/len(runs),"reported_tokens":sum(r["metrics"]["tokens"] for r in runs),"mean_iterations":sum(r["metrics"]["iterations"] for r in runs)/len(runs),"tool_events":sum(len(r["events"]) for r in runs)})
    with (output/"summary.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    note="# Repair benchmark\n\nProvider: "+settings.provider+" / "+settings.model+"\n\n"
    note+="| Strategy | Runs | Verified | Blocked | Success rate | Mean seconds |\n|---|---:|---:|---:|---:|---:|\n"
    for row in rows:
        rate="N/A" if row["success_rate"] is None else f'{row["success_rate"]:.1%}'
        note+=f'| {row["strategy"]} | {row["runs"]} | {row["verified_runs"]} | {row["blocked"]} | {rate} | {row["mean_seconds"]:.3f} |\n'
    (output/"summary.md").write_text(note,encoding="utf-8")
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="260"><rect width="640" height="260" fill="white"/><text x="20" y="28" font-family="Arial" font-size="18">Benchmark execution status</text>']
    for i,row in enumerate(rows):
        y=50+i*45
        svg.append(f'<text x="20" y="{y+20}" font-family="Arial">{row["strategy"]}</text><rect x="140" y="{y}" width="{row["blocked"]*80}" height="24" fill="#d69a39"/><text x="{150+row["blocked"]*80}" y="{y+19}" font-family="Arial">{row["blocked"]} blocked</text>')
    svg.append("</svg>")
    (output/"status.svg").write_text("".join(svg),encoding="utf-8")
    print(note)
if __name__=="__main__":
    asyncio.run(main())


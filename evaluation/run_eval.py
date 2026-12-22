"""Reproducible Mock demo evaluation (run with the API environment)."""
import asyncio
import json
import sys
import time
from pathlib import Path
from code_review_agent.storage import Repository
from code_review_agent.ingestion import source_file
from code_review_agent.review import ReviewEngine
from code_review_agent.contracts import ModelSettings
from code_review_agent.rag import retrieve

async def main():
    root = Path(__file__).resolve().parents[1]
    repo = Repository(":memory:")
    files = []
    for path in (root / "examples/mixed-language-demo").rglob("*"):
        if path.is_file():
            file, _ = source_file(path.name,path.read_bytes())
            if file:
                files.append(file)
    pid = repo.create("evaluation",files,[])["id"]
    engine = ReviewEngine(repo)
    start = time.monotonic()
    rid = engine.start(pid,ModelSettings())
    await engine.tasks[rid]
    review = repo.review(rid)
    expected = {("orders.py",3),("client.ts",1),("Inventory.java",2)}
    hits = {(f["file_path"],f["start_line"]) for f in review["findings"]}
    evidence = retrieve(repo,pid,"Lookup inventory")
    result = {"provider":"mock","model":review["model"],"state":review["state"],"expected_hits":len(expected & hits),"expected_total":len(expected),"verified":len(hits),"rejected":review["rejected"],"merged":review["merged"],"recall_at_5": int(any(e["file_path"]=="lookup.go" for e in evidence)), "index":review["index"],"seconds":round(time.monotonic()-start,3)}
    print(json.dumps(result,indent=2))
    target=root/"data"/"evaluation.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result,indent=2),encoding="utf-8")

if __name__ == "__main__":
    import sys
    if "--repair" in sys.argv:
        from run_repair_eval import main as repair_main
        asyncio.run(repair_main())
    else:
        asyncio.run(main())



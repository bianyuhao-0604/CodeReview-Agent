"""Evaluate retrieval on fixture source paths without putting reference paths in prompts."""

import json
from pathlib import Path

from code_review_agent.ingestion import source_file
from code_review_agent.rag import index, retrieve
from code_review_agent.repair import scenarios, source_snapshot, repair_retrieve
from code_review_agent.storage import Repository


def main():
    rows = []
    for scenario in scenarios().values():
        repo = Repository(":memory:")
        files = [
            source_file(path, content.encode())[0]
            for path, content in source_snapshot(scenario).items()
        ]
        pid = repo.create("evaluation", [f for f in files if f], [])["id"]
        index(repo, pid)
        expected = {
            scenario["path"],
            *(item["path"] for item in scenario.get("extra_injections", [])),
        }
        prior = {
            item["file_path"] for item in retrieve(repo, pid, scenario["task"], top_k=5)
        }
        reranked = {
            item["file_path"] for item in repair_retrieve(repo, pid, scenario["task"])
        }
        rows.append(
            {
                "id": scenario["id"],
                "expected_paths": sorted(expected),
                "prior_hit": len(prior & expected),
                "reranked_hit": len(reranked & expected),
                "retrieved": sorted(reranked),
            }
        )
        repo.db.close()
    root = Path(__file__).resolve().parents[1]
    (root / "data").mkdir(exist_ok=True)
    (root / "data/repair-retrieval-eval.json").write_text(
        json.dumps(rows, indent=2), encoding="utf-8"
    )
    total = sum(len(r["expected_paths"]) for r in rows)
    print(
        f"Expected target file hits: prior {sum(r['prior_hit'] for r in rows)}/{total}; reranked {sum(r['reranked_hit'] for r in rows)}/{total}"
    )


if __name__ == "__main__":
    main()

"""Exercise real Docker feedback with scripted model outputs, not an LLM benchmark."""

import asyncio
import json
from pathlib import Path
from unittest.mock import patch

from code_review_agent.contracts import ModelSettings
from code_review_agent.repair import RepairEngine, RepairRequest
from code_review_agent.storage import Repository


async def main():
    calls = 0

    async def scripted_response(settings, prompt):
        nonlocal calls
        calls += 1
        payload = json.loads(prompt)
        if calls == 1:
            old = "return width < 700 ? 2 : 2;"
            new = "return width < 700 ? 2 : 3;"
        else:
            feedback = payload["feedback"]
            if "desktop columns" not in feedback or "mobile columns" not in feedback:
                raise ValueError("Expected actual browser failure feedback was missing")
            old = "return width < 700 ? 2 : 3;"
            new = "return width < 700 ? 1 : 2;"
        return {
            "tool": "generate_patch",
            "edits": [{"path": "client/src/layout.ts", "old": old, "new": new}],
        }, None

    engine = RepairEngine(Repository(":memory:"))
    settings = ModelSettings(
        provider="openai_compatible",
        base_url="http://127.0.0.1:1/v1",
        model="scripted-feedback-validation",
        max_tokens=256,
    )
    with patch("code_review_agent.repair.generate", scripted_response):
        rid = engine.start(
            RepairRequest(
                scenario="ui-mobile",
                strategy="react",
                max_iterations=2,
                token_budget=100000,
            ),
            settings,
        )
        await engine.tasks[rid]
    result = engine.get(rid)
    output = (
        Path(__file__).resolve().parents[1] / "data" / "react-feedback-validation.json"
    )
    output.parent.mkdir(exist_ok=True)
    output.write_text(
        json.dumps(
            {
                "scope": "Scripted model responses; actual Docker acceptance and feedback",
                "result": result,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "state": result["state"],
                "tests": result["tests"],
                "metrics": result["metrics"],
            },
            indent=2,
        )
    )
    if (
        calls != 2
        or result["state"] != "verified"
        or [t["status"] for t in result["tests"]] != ["failed", "passed"]
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())

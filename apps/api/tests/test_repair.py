import asyncio

import pytest

from code_review_agent.contracts import ModelSettings
from code_review_agent.repair import (
    Edit,
    RepairEngine,
    RepairRequest,
    diff_files,
    mock_edits,
    safe_edit,
    scenarios,
    source_snapshot,
)
from code_review_agent.repair import TestResult as RunnerResult
from code_review_agent.storage import Repository


@pytest.mark.parametrize("scenario", list(scenarios()))
def test_scenario_patch(scenario):
    original = source_snapshot(scenarios()[scenario])
    patched = safe_edit(original, mock_edits(original))
    assert patched != original
    assert diff_files(original, patched).startswith("--- a/")
    assert original[scenarios()[scenario]["path"]] != patched[scenarios()[scenario]["path"]]


@pytest.mark.parametrize(
    "path", ["../secret", "/etc/passwd", "C:/secret", "server/package.json", "tests/hidden.ts"]
)
def test_patch_rejects_escape(path):
    with pytest.raises(ValueError):
        safe_edit({"server/src/a.ts": "old"}, [Edit(path=path, old="old", new="new")])


def test_patch_rejects_ambiguous_context():
    with pytest.raises(ValueError):
        safe_edit({"a.ts": "xx xx"}, [Edit(path="a.ts", old="xx", new="new")])


def test_engine_uses_runner_feedback():
    class StubRunner:
        async def run(self, folder):
            assert (folder / "client/src/layout.ts").exists()
            return RunnerResult(status="blocked", message="Test fixture: isolation not available")

    async def work():
        repository = Repository(":memory:")
        engine = RepairEngine(repository, StubRunner())
        rid = engine.start(RepairRequest(scenario="ui-mobile"), ModelSettings())
        await engine.tasks[rid]
        result = engine.get(rid)
        assert result["state"] == "blocked", result
        assert result["patch"]
        assert result["tests"][0]["status"] == "blocked"
        assert result["metrics"]["iterations"] == 1
        assert result["events"]

    asyncio.run(work())


def test_react_uses_failed_test_feedback(monkeypatch):
    import json

    from code_review_agent import repair

    seen = []

    async def fake_generate(settings, prompt):
        value = json.loads(prompt)
        seen.append(value)
        if value.get("feedback"):
            return {
                "tool": "generate_patch",
                "edits": [
                    {
                        "path": "client/src/layout.ts",
                        "old": "return width < 700 ? 2 : 3;",
                        "new": "return width < 700 ? 1 : 2;",
                    }
                ],
            }, 10
        return {
            "tool": "generate_patch",
            "edits": [
                {
                    "path": "client/src/layout.ts",
                    "old": "return width < 700 ? 2 : 2;",
                    "new": "return width < 700 ? 2 : 3;",
                }
            ],
        }, 10

    class FeedbackRunner:
        async def run(self, folder):
            code = (folder / "client/src/layout.ts").read_text()
            if "? 1 : 2" in code:
                return RunnerResult(status="passed", passed=1, message="Test fixture passed")
            return RunnerResult(
                status="failed", failed=1, message="Test fixture: incorrect mobile columns"
            )

    monkeypatch.setattr(repair, "generate", fake_generate)

    async def work():
        engine = RepairEngine(Repository(":memory:"), FeedbackRunner())
        config = ModelSettings(
            provider="openai_compatible", api_key="fake-key", model="example", max_tokens=2048
        )
        rid = engine.start(
            RepairRequest(scenario="ui-mobile", strategy="react", token_budget=100000), config
        )
        await engine.tasks[rid]
        result = engine.get(rid)
        assert result["state"] == "completed", result
        assert result["metrics"]["iterations"] == 2
        assert seen[-1]["feedback"] == "Test fixture: incorrect mobile columns"
        assert result["metrics"]["tokens"] == 20
        assert "fake-key" not in json.dumps(result)

    asyncio.run(work())

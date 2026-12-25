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
        assert result["state"] == "verified", result
        assert result["metrics"]["iterations"] == 2
        assert seen[-1]["feedback"] == "Test fixture: incorrect mobile columns"
        assert result["metrics"]["tokens"] == 20
        assert "fake-key" not in json.dumps(result)

    asyncio.run(work())


@pytest.mark.parametrize("scenario", list(scenarios()))
def test_mock_restores_reference_snapshot(scenario):
    from code_review_agent.repair import BENCHMARK

    before = source_snapshot(scenarios()[scenario])
    after = safe_edit(before, mock_edits(before))
    for path, content in after.items():
        assert content == (BENCHMARK / path).read_text(encoding="utf-8-sig"), path


def test_uploaded_snapshot_protects_tests():
    from code_review_agent.ingestion import source_file
    from code_review_agent.project_repair import uploaded_snapshot

    repo = Repository(":memory:")
    files = [
        source_file("app.py", b"def f():\n    return 1")[0],
        source_file("tests/test_app.py", b"import unittest")[0],
    ]
    pid = repo.create("uploaded", files, [])["id"]
    snapshot, protected = uploaded_snapshot(repo, pid)
    assert protected == {"tests/test_app.py"}
    with pytest.raises(ValueError):
        safe_edit(
            snapshot, [Edit(path="tests/test_app.py", old="import unittest", new="pass")], protected
        )
    assert repo.files(pid)[0]["content"] == snapshot["app.py"]


def test_uploaded_mock_reports_blocked():
    from code_review_agent.ingestion import source_file

    async def work():
        repo = Repository(":memory:")
        pid = repo.create("upload", [source_file("app.py", b"x = 1")[0]], [])["id"]
        engine = RepairEngine(repo)
        rid = engine.start(RepairRequest(project_id=pid, task="Fix x"), ModelSettings())
        await engine.tasks[rid]
        result = engine.get(rid)
        assert result["state"] == "blocked"
        assert not result["verified"]
        assert repo.files(pid)[0]["content"] == "x = 1"

    asyncio.run(work())


def test_tools_cannot_read_external_path():
    from code_review_agent.repair import Action, inspect_source

    with pytest.raises(ValueError):
        inspect_source(Action(tool="read_file", path="../secret"), {"a.py": "pass"}, [], "", "")


def test_upload_repair_real_provider_with_stub_runner(monkeypatch):
    from code_review_agent import project_repair, repair
    from code_review_agent.ingestion import source_file

    async def generate(settings, prompt):
        return {
            "tool": "generate_patch",
            "edits": [{"path": "app.py", "old": "return 1", "new": "return 2"}],
        }, 10

    async def runner(folder, files, protected):
        assert "return 2" in (folder / "app.py").read_text()
        assert "test_app.py" in protected
        return RunnerResult(status="passed", passed=1, message="Test adapter fixture")

    monkeypatch.setattr(repair, "generate", generate)
    monkeypatch.setattr(project_repair, "run_uploaded", runner)

    async def work():
        repo = Repository(":memory:")
        pid = repo.create(
            "upload",
            [
                source_file("app.py", b"def f():\n    return 1")[0],
                source_file("test_app.py", b"import unittest")[0],
            ],
            [],
        )["id"]
        engine = RepairEngine(repo)
        rid = engine.start(
            RepairRequest(project_id=pid, task="Fix f", strategy="direct"),
            ModelSettings(provider="openai_compatible", api_key="test-key", model="test"),
        )
        await engine.tasks[rid]
        result = engine.get(rid)
        assert result["state"] == "completed", result
        assert not result["verified"]
        assert "+    return 2" in result["patch"]
        assert "return 1" in repo.files(pid)[0]["content"]

    asyncio.run(work())


def test_repair_cancel_and_recovery():
    async def work():
        repo = Repository(":memory:")
        engine = RepairEngine(repo)
        rid = engine.start(RepairRequest(scenario="ui-mobile"), ModelSettings())
        result = await engine.cancel(rid)
        assert result["state"] == "cancelled"
        interrupted = {**result, "id": "interrupted", "state": "running"}
        engine.save(interrupted)
        restarted = RepairEngine(repo)
        assert restarted.get("interrupted")["state"] == "failed"

    asyncio.run(work())


def test_delete_uploaded_project_cleans_repair_history():
    from fastapi.testclient import TestClient

    from code_review_agent.main import create_app

    with TestClient(create_app(Repository(":memory:"))) as client:
        p = client.post(
            "/api/v1/projects/snippet",
            json={"name": "uploaded", "file_path": "app.py", "content": "x = 1"},
        ).json()
        rid = client.post("/api/v1/repairs", json={"project_id": p["id"], "task": "Fix x"}).json()[
            "id"
        ]
        assert client.delete("/api/v1/projects/" + p["id"]).status_code == 200
        assert client.get("/api/v1/repairs/" + rid).status_code == 404


def test_unified_diff_no_newline():
    patch = diff_files({"a.py": "old"}, {"a.py": "new"})
    assert "-old\n\\ No newline at end of file\n+new\n" in patch


def test_no_scenario_reference_in_catalog():
    from code_review_agent.repair import public_scenarios

    catalog = public_scenarios()
    assert len(catalog) == 20
    for category in ("ui", "database", "security", "logic"):
        assert len([s for s in catalog if s["category"] == category]) == 5
    assert all(set(s) == {"id", "category", "task"} for s in catalog)


def test_database_observation_is_fixture_only():
    from code_review_agent.repair import Action, inspect_source

    action = Action(tool="query_test_database", query="arbitrary command")
    assert inspect_source(action, {}, [], "", "").status == "blocked"
    observed = inspect_source(action, {}, [], "", "", {"task_count": 3})
    assert observed.status == "ok"
    assert '"task_count": 3' in observed.data


def test_ui_retrieval_includes_layout():
    from code_review_agent.ingestion import source_file
    from code_review_agent.rag import index
    from code_review_agent.repair import repair_retrieve

    scenario = scenarios()["ui-mobile"]
    repo = Repository(":memory:")
    files = [source_file(p, c.encode())[0] for p, c in source_snapshot(scenario).items()]
    pid = repo.create("retrieve", [f for f in files if f], [])["id"]
    index(repo, pid)
    evidence = repair_retrieve(repo, pid, scenario["task"])
    assert "client/src/layout.ts" in {e["file_path"] for e in evidence}
    assert sum(len(e["snippet"]) for e in evidence) <= 3600


def test_database_count_retrieval_includes_defective_query():
    from code_review_agent.ingestion import source_file
    from code_review_agent.rag import index
    from code_review_agent.repair import repair_retrieve

    scenario = scenarios()["database-count"]
    repo = Repository(":memory:")
    files = [source_file(p, c.encode())[0] for p, c in source_snapshot(scenario).items()]
    pid = repo.create("retrieve", [f for f in files if f], [])["id"]
    index(repo, pid)
    evidence = repair_retrieve(repo, pid, scenario["task"])
    app = next(e for e in evidence if e["file_path"] == "server/src/app.ts")
    assert "Task.countDocuments({})" in app["snippet"]
    assert sum(len(e["snippet"]) for e in evidence) <= 3600


def test_verifier_rejects_unrelated_baseline_failure():
    from code_review_agent.repair import DockerRunner

    class FixtureRunner(DockerRunner):
        def __init__(self):
            self.calls = 0

        async def run(self, folder):
            self.calls += 1
            if self.calls == 1:
                return RunnerResult(
                    status="failed",
                    failed=1,
                    message="Fixture failure",
                    failures=["unrelated test"],
                )
            return RunnerResult(status="passed", passed=25, message="Fixture passes")

    async def work():
        engine = RepairEngine(Repository(":memory:"), FixtureRunner())
        rid = engine.start(RepairRequest(scenario="ui-mobile"), ModelSettings())
        await engine.tasks[rid]
        assert engine.get(rid)["state"] == "blocked"
        assert not engine.get(rid)["verified"]

    asyncio.run(work())


def test_test_result_rejects_empty_pass():
    with pytest.raises(ValueError):
        RunnerResult(status="passed", passed=0, message="empty")


def test_mongo_infrastructure_retries_once():
    from code_review_agent.repair import DockerRunner

    class FixtureRunner(DockerRunner):
        def __init__(self):
            self.calls = 0

        async def _run_once(self, folder):
            self.calls += 1
            if self.calls == 1:
                return RunnerResult(
                    status="blocked", message="Disposable MongoDB did not become ready"
                )
            return RunnerResult(status="passed", passed=25, message="Fixture passes")

    runner = FixtureRunner()
    result = asyncio.run(runner.run(None))
    assert runner.calls == 2
    assert result.status == "passed"
    assert result.infrastructure_retries == 1
    assert result.infrastructure_retry_reason == "Disposable MongoDB did not become ready"


def test_eval_summary_excludes_credentials(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    from code_review_agent import repair_routes
    from code_review_agent.main import create_app

    folder = tmp_path / "data" / "repair-evaluation"
    folder.mkdir(parents=True)
    (folder / "conditions.json").write_text(
        '{"provider":"mock","model":"mock","api_key":"secret-value"}'
    )
    (folder / "summary.csv").write_text("strategy,runs,verified\ndirect,1,0\n")
    monkeypatch.setattr(repair_routes, "ROOT", tmp_path)
    with TestClient(create_app(Repository(":memory:"))) as client:
        response = client.get("/api/v1/repair-evaluations")
        assert response.status_code == 200
        assert "secret-value" not in response.text
        assert response.json()[0]["rows"][0]["runs"] == "1"


def test_real_batch_stops_after_unverified_pilot(monkeypatch, tmp_path):
    import time
    from types import SimpleNamespace

    from fastapi.testclient import TestClient

    from code_review_agent import repair_routes
    from code_review_agent.main import create_app

    folder = tmp_path / "data"
    folder.mkdir()
    (folder / "repair-baseline.json").write_text('{"status":"passed"}', encoding="utf-8")
    monkeypatch.setattr(repair_routes, "ROOT", tmp_path)
    calls = []

    async def evaluate(argv, settings, progress):
        calls.append(argv)
        assert settings.api_key == "test-only-key"
        progress(4, 4, "failed")
        return [{"state": "failed"}] * 4

    original_import = repair_routes.importlib.import_module

    def import_evaluator(name):
        if name == "evaluation.run_repair_eval":
            return SimpleNamespace(main=evaluate)
        return original_import(name)

    monkeypatch.setattr(repair_routes.importlib, "import_module", import_evaluator)
    with TestClient(create_app(Repository(":memory:"))) as client:
        route = "/api/v1/repair-evaluation-batch"
        assert client.post(route).status_code == 400
        client.put(
            "/api/v1/session/model-settings",
            json={
                "provider": "openai_compatible",
                "model": "test-model",
                "api_key": "test-only-key",
            },
        ).raise_for_status()
        assert client.post(route).is_success
        for _ in range(50):
            response = client.get(route)
            if response.json()["state"] == "failed":
                break
            time.sleep(0.01)
        assert response.json()["state"] == "failed"
        assert response.json()["phase"] == "small"
        assert "test-only-key" not in response.text
        assert calls == [["--scenario", "ui-mobile", "--run-name", "representative"]]

import asyncio
import csv
import importlib
import json

from fastapi import Request
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse

from .provider_http import validate_connection
from .repair import ROOT, TERMINAL, RepairEngine, RepairRequest, public_scenarios, scenarios


def register_repair_routes(app, repo, settings):
    engine = RepairEngine(repo)
    app.state.repair_engine = engine
    p = "/api/v1"
    batch: dict = {"state": "idle", "phase": "", "completed": 0, "total": 0}
    batch_task: asyncio.Task | None = None

    @app.get(p + "/repair-evaluation-batch")
    async def evaluation_batch():
        return batch

    @app.post(p + "/repair-evaluation-batch")
    async def start_batch(request: Request, scenario: str = "ui-mobile"):
        nonlocal batch_task
        if batch_task and not batch_task.done():
            raise ValueError("An evaluation batch is already running")
        if engine.tasks:
            raise ValueError("Finish the current repair before starting evaluation")
        if scenario not in scenarios():
            raise ValueError("Unknown benchmark scenario")
        configured = settings(request).model_copy(deep=True)
        if configured.provider == "mock":
            raise ValueError("Configure a real model in Model Settings first")
        validate_connection(configured)
        baseline = ROOT / "data/repair-baseline.json"
        if (
            not baseline.is_file()
            or json.loads(baseline.read_text(encoding="utf-8")).get("status") != "passed"
        ):
            raise ValueError("The local clean Docker benchmark must pass before evaluation")

        batch.update(
            state="running", phase="small", completed=0, total=4, message="", model=configured.model
        )

        def progress(completed, total, last_state):
            batch.update(completed=completed, total=total, last_state=last_state)

        async def run_batch():
            try:
                evaluate = importlib.import_module("evaluation.run_repair_eval").main
                small = await evaluate(
                    ["--scenario", scenario, "--run-name", "representative"], configured, progress
                )
                if len(small) != 4 or not all(r["state"] == "verified" for r in small):
                    batch.update(
                        state="failed",
                        message="Small comparison did not verify all four strategies; full run was not started",
                    )
                    return
                batch.update(phase="full", completed=0, total=80)
                await evaluate(["--run-name", "final", "--concurrency", "1"], configured, progress)
                batch.update(state="completed", message="Evaluation finished; see measured reports")
            except asyncio.CancelledError:
                batch.update(
                    state="cancelled", message="Evaluation cancelled; completed results retained"
                )
                raise
            except Exception:  # noqa: BLE001 - background task must leave a terminal state; avoid leaking provider details
                batch.update(
                    state="failed",
                    message="Evaluation could not complete; inspect the local results and runtime",
                )

        batch_task = asyncio.create_task(run_batch())
        return batch

    @app.post(p + "/repair-evaluation-batch/cancel")
    async def cancel_batch():
        if batch_task and not batch_task.done():
            batch_task.cancel()
            await asyncio.gather(batch_task, return_exceptions=True)
            batch.update(state="cancelled")
        return batch

    @app.get(p + "/benchmarks")
    async def benchmarks():
        return public_scenarios()

    @app.get(p + "/repairs")
    async def repairs():
        return engine.list()

    @app.get(p + "/repair-evaluations")
    async def evaluations():
        data_root = (ROOT / "data").resolve()
        names = (
            "repair-evaluation-final",
            "repair-evaluation-live-final",
            "repair-evaluation-live-representative",
            "repair-evaluation-retry",
            "repair-evaluation-representative",
            "repair-evaluation-final-wsl-first-pass",
            "repair-evaluation-final-wsl-second-pass",
            "repair-evaluation",
            "repair-evaluation-live",
            "repair-evaluation-live-small-output",
            "repair-evaluation-live-comparison",
            "repair-evaluation-live-reranked",
            "repair-evaluation-live-focused",
        )
        reports = []
        for name in names:
            folder = (data_root / name).resolve()
            if not folder.is_relative_to(data_root):
                continue
            csv_path = folder / "summary.csv"
            conditions_path = folder / "conditions.json"
            if not csv_path.is_file() or not conditions_path.is_file():
                continue
            if not csv_path.resolve().is_relative_to(
                folder
            ) or not conditions_path.resolve().is_relative_to(folder):
                continue
            conditions = json.loads(conditions_path.read_text(encoding="utf-8"))
            with csv_path.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            reports.append(
                {
                    "id": name,
                    "conditions": {
                        key: conditions.get(key)
                        for key in (
                            "provider",
                            "model",
                            "time_budget",
                            "token_budget",
                            "max_output_tokens",
                            "max_iterations",
                        )
                    },
                    "rows": rows,
                }
            )
        return reports

    @app.post(p + "/repairs")
    async def start(value: RepairRequest, request: Request):
        if batch_task and not batch_task.done():
            raise ValueError("An evaluation batch is running")
        return {"id": engine.start(value, settings(request).model_copy(deep=True))}

    @app.get(p + "/repairs/{rid}")
    async def get(rid: str):
        return engine.get(rid)

    @app.post(p + "/repairs/{rid}/cancel")
    async def cancel(rid: str):
        return await engine.cancel(rid)

    @app.get(p + "/repairs/{rid}/events")
    async def events(rid: str, request: Request):
        engine.get(rid)

        async def stream():
            last = 0
            while not await request.is_disconnected():
                repair = engine.get(rid)
                for event in repair["events"][last:]:
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                last = len(repair["events"])
                if repair["state"] in TERMINAL:
                    break
                await asyncio.sleep(0.25)

        return StreamingResponse(stream(), media_type="text/event-stream")

    @app.get(p + "/repairs/{rid}/export")
    async def export(rid: str, format: str = "json"):
        result = engine.get(rid)
        if format == "diff":
            return PlainTextResponse(
                result["patch"], headers={"Content-Disposition": "attachment; filename=repair.diff"}
            )
        return JSONResponse(
            result, headers={"Content-Disposition": "attachment; filename=repair.json"}
        )

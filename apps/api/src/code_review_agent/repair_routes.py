import asyncio
import csv
import json

from fastapi import Request
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse

from .repair import ROOT, TERMINAL, RepairEngine, RepairRequest, public_scenarios


def register_repair_routes(app, repo, settings):
    engine = RepairEngine(repo)
    app.state.repair_engine = engine
    p = "/api/v1"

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
            "repair-evaluation",
            "repair-evaluation-final",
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

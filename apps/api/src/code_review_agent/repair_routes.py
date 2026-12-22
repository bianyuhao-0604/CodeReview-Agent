import asyncio
import json

from fastapi import Request
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse

from .repair import TERMINAL, RepairEngine, RepairRequest, public_scenarios


def register_repair_routes(app, repo, settings):
    engine = RepairEngine(repo)
    p = "/api/v1"

    @app.get(p + "/benchmarks")
    async def benchmarks():
        return public_scenarios()

    @app.get(p + "/repairs")
    async def repairs():
        return engine.list()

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

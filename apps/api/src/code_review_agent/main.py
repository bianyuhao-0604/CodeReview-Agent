import asyncio
import json
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse

from .contracts import ModelSettings, ReviewRequest, Snippet
from .ingestion import MAX_ARCHIVE, import_zip, source_file
from .model_catalog import presets as provider_presets
from .provider_http import ProviderError, base_url, requires_key, validate_connection
from .providers import provider_for
from .rag import index
from .repair_routes import register_repair_routes
from .review import TERMINAL, ReviewEngine
from .storage import default_repository


def create_app(repo=None):
    repo = repo or default_repository()
    engine = ReviewEngine(repo)
    sessions = {}
    app = FastAPI(title="CodeReview Agent")
    p = "/api/v1"

    @app.exception_handler(ValueError)
    @app.exception_handler(KeyError)
    async def error(request, exc):
        missing = isinstance(exc, KeyError)
        return JSONResponse(
            status_code=404 if missing else 400,
            content={
                "code": "not_found" if missing else "invalid_request",
                "message": "资源不存在" if missing else str(exc),
                "request_id": uuid.uuid4().hex,
                "retryable": isinstance(exc, ProviderError) and exc.retryable,
                "details": [],
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return JSONResponse(
            status_code=422,
            content={
                "code": "validation_error",
                "message": "请求字段无效",
                "request_id": uuid.uuid4().hex,
                "retryable": False,
                "details": [
                    {"location": list(error["loc"]), "type": error["type"]}
                    for error in exc.errors()
                ],
            },
        )

    def settings(request):
        now = time.monotonic()
        for sid in list(sessions):
            if sessions[sid][0] < now:
                del sessions[sid]
        entry = sessions.get(request.cookies.get("review_session"))
        return entry[1] if entry else ModelSettings()

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.get(p + "/providers/presets")
    async def presets():
        return provider_presets()

    @app.get(p + "/session/model-settings")
    async def get_settings(request: Request):
        value = settings(request)
        return {
            **value.model_dump(exclude={"api_key"}),
            "configured": bool(value.api_key),
            "requires_key": requires_key(value),
        }

    @app.put(p + "/session/model-settings")
    async def put_settings(value: ModelSettings, request: Request, response: Response):
        if value.provider != "mock":
            base_url(value)
        old = settings(request)
        sid = request.cookies.get("review_session")
        if not sid or sid not in sessions:
            sid = uuid.uuid4().hex
        if not value.api_key and old.provider == value.provider and old.base_url == value.base_url:
            value.api_key = old.api_key
        sessions[sid] = (time.monotonic() + 3600, value)
        response.set_cookie("review_session", sid, httponly=True, samesite="strict", max_age=3600)
        return {
            **value.model_dump(exclude={"api_key"}),
            "configured": bool(value.api_key),
            "requires_key": requires_key(value),
        }

    @app.delete(p + "/session/credentials")
    async def clear(request: Request):
        settings(request).api_key = ""
        return {"configured": False}

    @app.post(p + "/providers/test")
    async def test(request: Request):
        value = settings(request)
        return await provider_for(value).health_check(value)

    @app.get(p + "/providers/models")
    async def models(request: Request):
        value = settings(request)
        return await provider_for(value).list_models(value)

    @app.get(p + "/projects")
    async def projects():
        return repo.projects()

    @app.post(p + "/projects/upload")
    async def upload(file: UploadFile):
        raw = await file.read(MAX_ARCHIVE + 1)
        await file.close()
        files, skipped = import_zip(raw)
        return repo.create((file.filename or "Project")[:100], files, skipped)

    @app.post(p + "/projects/snippet")
    async def snippet(value: Snippet):
        file, reason = source_file(value.file_path, value.content.encode())
        if not file:
            raise ValueError(reason)
        return repo.create(value.name, [file], [])

    @app.post(p + "/projects/demo")
    async def demo():
        folder = Path(__file__).resolve().parents[4] / "examples" / "mixed-language-demo"
        files = []
        for path in folder.rglob("*"):
            if path.is_file():
                file, _ = source_file(path.relative_to(folder).as_posix(), path.read_bytes())
                if file:
                    files.append(file)
        return repo.create("Mixed language demo", files, [])

    @app.get(p + "/projects/{pid}")
    async def project(pid: str):
        return repo.project(pid)

    @app.get(p + "/projects/{pid}/files")
    async def files(pid: str):
        repo.project(pid)
        return [{k: v for k, v in f.items() if k != "content"} for f in repo.files(pid)]

    @app.get(p + "/projects/{pid}/files/content")
    async def content(pid: str, path: str):
        for file in repo.files(pid):
            if file["path"] == path:
                return file
        raise KeyError(path)

    @app.delete(p + "/projects/{pid}")
    async def delete(pid: str):
        for review in repo.project(pid)["reviews"]:
            await engine.cancel(review["id"])
        await app.state.repair_engine.delete_project(pid)
        repo.delete(pid)
        return {"deleted": True}

    @app.post(p + "/projects/{pid}/index")
    async def create_index(pid: str):
        return index(repo, pid)

    @app.get(p + "/projects/{pid}/index/status")
    async def index_status(pid: str):
        repo.project(pid)
        return {
            "chunks": repo.db.execute(
                "SELECT COUNT(*) FROM chunks WHERE project_id=?", (pid,)
            ).fetchone()[0]
        }

    @app.post(p + "/reviews")
    async def start(value: ReviewRequest, request: Request):
        config = settings(request)
        if config.provider != "mock":
            validate_connection(config)
        if any(repo.review(r)["project_id"] == value.project_id for r in engine.tasks):
            raise ValueError("项目已有运行任务")
        return {"id": engine.start(value.project_id, config.model_copy(deep=True))}

    @app.get(p + "/reviews/{rid}")
    async def review(rid: str):
        return repo.review(rid)

    @app.get(p + "/reviews/{rid}/findings")
    async def findings(
        rid: str,
        severity: str = "",
        category: str = "",
        path: str = "",
        confidence: float = 0,
        offset: int = 0,
        limit: int = 100,
    ):
        items = [
            f
            for f in repo.review(rid)["findings"]
            if (not severity or severity == f["severity"])
            and (not category or category == f["category"])
            and (not path or path == f["file_path"])
            and f["confidence"] >= confidence
        ]
        return {
            "total": len(items),
            "items": items[max(0, offset) : max(0, offset) + min(200, max(1, limit))],
        }

    @app.get(p + "/reviews/{rid}/events")
    async def events(rid: str, request: Request):
        repo.review(rid)

        async def stream():
            last = int(request.headers.get("last-event-id", "0"))
            while not await request.is_disconnected():
                review = repo.review(rid)
                for event in review["events"]:
                    if event["event_id"] > last:
                        last = event["event_id"]
                        yield f"id: {last}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"
                if review["state"] in TERMINAL:
                    break
                await asyncio.sleep(0.3)

        return StreamingResponse(
            stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
        )

    @app.post(p + "/reviews/{rid}/cancel")
    async def cancel(rid: str):
        return await engine.cancel(rid)

    @app.get(p + "/reviews/{rid}/export")
    async def export(rid: str, format: str = "json"):
        review = repo.review(rid)
        if format == "md":
            text = f"# CodeReview Agent\n\nProvider: {review['provider']} / {review['model']}\n\nState: {review['state']}\n"
            for f in review["findings"]:
                text += f"\n## {f['title']}\n\n{f['severity']} · {f['file_path']}:{f['start_line']}\n\n{f['message']}\n\n建议：{f['suggestion']}\n"
            return PlainTextResponse(
                text, headers={"Content-Disposition": "attachment; filename=review.md"}
            )
        return JSONResponse(
            review, headers={"Content-Disposition": "attachment; filename=review.json"}
        )

    register_repair_routes(app, repo, settings)
    return app


app = create_app()

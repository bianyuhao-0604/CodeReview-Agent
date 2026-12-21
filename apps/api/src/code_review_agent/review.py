import asyncio
import hashlib
import time
import uuid

from .provider_http import ProviderError
from .providers import local_rules, provider_for
from .rag import index, retrieve
from .static_analysis import ruff_candidates

CATEGORIES = ("bug", "security", "maintainability")
TERMINAL = {"completed", "failed", "cancelled"}


def verify(candidate, files, context, agent):
    file = files.get(candidate.file_path)
    if not file:
        return None
    lines = file["content"].splitlines()
    if not 1 <= candidate.start_line <= candidate.end_line <= len(lines):
        return None
    quote = "\n".join(lines[candidate.start_line - 1 : candidate.end_line])
    if not candidate.quote.strip() or candidate.quote.strip() not in quote:
        return None
    fingerprint = hashlib.sha256(
        f"{candidate.file_path}:{candidate.category}:{quote}".encode()
    ).hexdigest()
    return {
        **candidate.model_dump(),
        "id": fingerprint[:24],
        "fingerprint": fingerprint,
        "agents": [agent, "verifier"],
        "verification_status": "verified",
        "evidence": [
            {
                "type": "source",
                "file_path": candidate.file_path,
                "start_line": candidate.start_line,
                "end_line": candidate.end_line,
                "quote": quote,
            }
        ],
        "retrieved_context": context,
        "static_analysis_refs": [agent] if agent == "static_analysis" else [],
    }


class ReviewEngine:
    def __init__(self, repo):
        self.repo = repo
        self.tasks = {}

    def start(self, pid, settings):
        self.repo.project(pid)
        rid = uuid.uuid4().hex
        self.repo.save_review(
            rid,
            pid,
            "created",
            {"findings": [], "events": [], "model": settings.model, "provider": settings.provider},
        )
        self.tasks[rid] = asyncio.create_task(self.run(rid, pid, settings))
        return rid

    async def run(self, rid, pid, settings):
        result = {
            "events": [],
            "findings": [],
            "model": settings.model,
            "provider": settings.provider,
            "failures": [],
            "rejected": 0,
            "merged": 0,
        }
        state = "created"

        def emit(kind, **payload):
            result["events"].append(
                {
                    "event_id": len(result["events"]) + 1,
                    "review_id": rid,
                    "timestamp": time.time(),
                    "type": kind,
                    "payload": payload,
                }
            )
            self.repo.save_review(rid, pid, state, result)

        try:
            state = "indexing"
            emit("review.started")
            idx = index(self.repo, pid)
            result["index"] = idx
            emit("index.progress", **idx)
            state = "analyzing"
            chunks = [
                dict(row)
                for row in self.repo.db.execute("SELECT * FROM chunks WHERE project_id=?", (pid,))
            ]
            files = {f["path"]: f for f in self.repo.files(pid)}
            adapter = provider_for(settings)
            semaphore = asyncio.Semaphore(3)

            async def agent(category):
                name = category + "_review"
                start = time.monotonic()
                emit("agent.started", agent=name)
                output = []
                try:
                    async with semaphore:
                        for chunk in chunks:
                            evidence = retrieve(
                                self.repo,
                                pid,
                                category + " " + chunk["content"][:1800],
                                chunk["id"],
                            )
                            for attempt in range(2):
                                try:
                                    candidates = await asyncio.wait_for(
                                        adapter.complete(settings, category, chunk, evidence), 180
                                    )
                                    break
                                except ProviderError as exc:
                                    if attempt or not exc.retryable:
                                        raise
                            output.extend(
                                (c, evidence, name) for c in candidates if c.category == category
                            )
                    emit(
                        "agent.completed",
                        agent=name,
                        duration=round(time.monotonic() - start, 2),
                        count=len(output),
                    )
                except Exception as exc:  # noqa: BLE001 - isolate workflow failures from other tasks
                    result["failures"].append(name)
                    reason = str(exc) if isinstance(exc, ProviderError) else "审查失败"
                    emit("agent.failed", agent=name, reason=reason)
                return output

            emit("agent.started", agent="static_analysis")
            static = [
                (c, [], "static_analysis")
                for chunk in chunks
                for cat in CATEGORIES
                for c in local_rules(chunk, cat)
            ]
            ruff_results, static_status = await ruff_candidates(files)
            static.extend((c, [], "static_analysis") for c in ruff_results)
            emit(
                "agent.completed", agent="static_analysis", count=len(static), status=static_status
            )
            outputs = await asyncio.wait_for(
                asyncio.gather(*(agent(c) for c in CATEGORIES)), timeout=900
            )
            state = "verifying"
            emit("agent.started", agent="verifier")
            verified = {}
            for candidate, evidence, name in static + [item for group in outputs for item in group]:
                finding = verify(candidate, files, evidence, name)
                if not finding:
                    result["rejected"] += 1
                    continue
                key = finding["fingerprint"]
                if key in verified:
                    existing = verified[key]
                    existing["agents"] = sorted(set(existing["agents"] + finding["agents"]))
                    existing["retrieved_context"] = (
                        finding["retrieved_context"] or existing["retrieved_context"]
                    )
                    result["merged"] += 1
                else:
                    verified[key] = finding
            result["findings"] = list(verified.values())
            emit("agent.completed", agent="verifier", count=len(verified))
            state = "synthesizing"
            emit("agent.started", agent="reporter")
            result["summary"] = {
                "files": len(files),
                "findings": len(verified),
                "partial": bool(result["failures"]),
            }
            emit("agent.completed", agent="reporter")
            state = "completed"
            emit("review.completed")
        except asyncio.CancelledError:
            state = "cancelled"
            emit("review.cancelled")
        except Exception:  # noqa: BLE001 - isolate workflow failures from other tasks
            state = "failed"
            emit("review.failed", reason="审查任务失败")
        finally:
            self.tasks.pop(rid, None)

    async def cancel(self, rid):
        task = self.tasks.get(rid)
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            self.tasks.pop(rid, None)
            review = self.repo.review(rid)
            if review["state"] not in TERMINAL:
                self.repo.save_review(
                    rid,
                    review["project_id"],
                    "cancelled",
                    {k: v for k, v in review.items() if k not in {"id", "project_id", "state"}},
                )
        return self.repo.review(rid)

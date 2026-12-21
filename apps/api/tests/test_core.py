import asyncio
import io
import zipfile

import pytest

from code_review_agent.contracts import Candidate, ModelSettings
from code_review_agent.ingestion import import_zip, source_file
from code_review_agent.rag import index, retrieve
from code_review_agent.review import ReviewEngine, verify
from code_review_agent.storage import Repository


def test_zip_escape():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        z.writestr("../leak.py", "pass")
    with pytest.raises(ValueError):
        import_zip(stream.getvalue())


def project(repo):
    files = [
        source_file(
            "orders.py",
            b"def f(items):\n    for i in range(len(items) + 1):\n        print(items[i])",
        )[0],
        source_file("client.py", b"from orders import f\nf([])")[0],
    ]
    return repo.create("demo", files, [])


def test_index_and_delete():
    repo = Repository(":memory:")
    pid = project(repo)["id"]
    assert index(repo, pid)["chunks"] > 0
    assert index(repo, pid)["added"] == 0
    assert retrieve(repo, pid, "orders f")
    repo.delete(pid)
    assert repo.db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 0
    assert repo.db.execute("SELECT COUNT(*) FROM chunk_fts").fetchone()[0] == 0


def test_review_and_verifier():
    async def work():
        repo = Repository(":memory:")
        pid = project(repo)["id"]
        engine = ReviewEngine(repo)
        rid = engine.start(pid, ModelSettings())
        await engine.tasks[rid]
        review = repo.review(rid)
        assert review["state"] == "completed"
        assert review["findings"]
        assert review["merged"] > 0
        assert review["provider"] == "mock"
        candidate = Candidate(
            title="bad",
            category="bug",
            severity="high",
            confidence=1,
            file_path="orders.py",
            start_line=99,
            end_line=99,
            quote="fake",
            message="bad",
            suggestion="fix",
        )
        assert verify(candidate, {f["path"]: f for f in repo.files(pid)}, [], "test") is None

    asyncio.run(work())


def test_redaction():
    f, _ = source_file("secrets.py", b'api_key = "secret_123"')
    assert "secret_123" not in f["content"]


def test_cancel_immediately():
    async def work():
        repo = Repository(":memory:")
        engine = ReviewEngine(repo)
        rid = engine.start(project(repo)["id"], ModelSettings())
        cancelled = await engine.cancel(rid)
        assert cancelled["state"] == "cancelled"
        assert rid not in engine.tasks

    asyncio.run(work())

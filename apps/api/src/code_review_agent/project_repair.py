"""Restricted uploaded-project profile. No uploaded command or dependency is run on host."""

import asyncio
import json
import re
import uuid
from pathlib import PurePosixPath

from .ingestion import safe_path


def uploaded_snapshot(repo, project_id):
    files = {}
    protected = set()
    for row in repo.files(project_id):
        path = safe_path(row["path"])
        parts = PurePosixPath(path).parts
        if any(
            part.lower() in {".git", ".", ".."}
            or part.split(".")[0].upper()
            in {
                "CON",
                "PRN",
                "AUX",
                "NUL",
                *(f"COM{i}" for i in range(1, 10)),
                *(f"LPT{i}" for i in range(1, 10)),
            }
            for part in parts
        ):
            raise ValueError("Unsafe snapshot path")
        if path.casefold() in {p.casefold() for p in files}:
            raise ValueError("Duplicate snapshot path")
        files[path] = row["content"]
        if (
            any(
                part.lower() in {"test", "tests", "__tests__", "spec", "specs", "fixtures"}
                for part in parts[:-1]
            )
            or parts[-1].lower() in {"test.py", "conftest.py"}
            or parts[-1].lower().startswith("test_")
            or re.search(r"(?:_test|\.test|\.spec)\.[^.]+$", parts[-1], re.IGNORECASE)
        ):
            protected.add(path)
    if not files:
        raise ValueError("Project has no imported source")
    return files, protected


PYTHON_HARNESS = """
import io,json,os,sys,unittest
sys.path.insert(0,'/input')
start='/input/tests' if os.path.isdir('/input/tests') else '/input'
suite=unittest.defaultTestLoader.discover(start,pattern='test_*.py')
stream=io.StringIO()
result=unittest.TextTestRunner(stream=stream,verbosity=1).run(suite)
failed=len(result.failures)+len(result.errors)
count=result.testsRun
names=[str(test.id())[:200] for test,_ in result.failures+result.errors]
print(json.dumps({'status':'passed' if result.wasSuccessful() and count>len(result.skipped) else 'failed','passed':max(0,count-failed-len(result.skipped)),'failed':failed,'message':'Uploaded unittest suite executed in Docker' if count else 'No tests executed','failures':names}),flush=True)
os._exit(0 if result.wasSuccessful() and count>len(result.skipped) else 1)
"""


async def run_uploaded(folder, files, protected):
    from .repair import TestResult, docker_source, find_docker

    if not all(path.endswith(".py") for path in files) or not any(
        PurePosixPath(p).name.startswith("test_") and p.endswith(".py") for p in protected
    ):
        return TestResult(
            status="blocked",
            message="Supported uploaded test profile: pure Python standard-library unittest, with test_*.py files",
        )
    docker = find_docker()
    if not docker:
        return TestResult(
            status="blocked", message="Docker CLI unavailable; uploaded source was not executed"
        )
    name = "review-upload-" + uuid.uuid4().hex
    args = [
        *docker,
        "run",
        "--rm",
        "--pull",
        "never",
        "--name",
        name,
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--user",
        "1000:1000",
        "--memory",
        "512m",
        "--cpus",
        "1",
        "--pids-limit",
        "64",
        "--tmpfs",
        "/tmp:rw,size=64m",
        "--mount",
        f"type=bind,source={docker_source(folder)},target=/input,readonly",
        "python:3.12-slim",
        "python",
        "-B",
        "-I",
        "-c",
        PYTHON_HARNESS,
    ]
    process = await asyncio.create_subprocess_exec(
        *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL
    )

    async def read_report():
        buffer = bytearray()
        while block := await process.stdout.read(4096):
            buffer.extend(block)
            if len(buffer) > 65536:
                raise ValueError("Container output exceeded 64 KiB")
        await process.wait()
        return bytes(buffer)

    try:
        stdout = await asyncio.wait_for(read_report(), 90)
    except (TimeoutError, asyncio.CancelledError, ValueError) as exc:
        cleanup = await asyncio.create_subprocess_exec(
            *docker,
            "rm",
            "-f",
            name,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            await asyncio.wait_for(cleanup.wait(), 15)
        except TimeoutError:
            cleanup.kill()
            await cleanup.wait()
        finally:
            if process.returncode is None:
                process.kill()
            await process.wait()
        if isinstance(exc, ValueError):
            return TestResult(status="failed", message=str(exc))
        raise
    if process.returncode not in (0, 1):
        return TestResult(
            status="blocked",
            message="Python Docker image or isolation runtime unavailable; pull python:3.12-slim",
        )
    try:
        return TestResult.model_validate(json.loads(stdout.splitlines()[-1]))
    except (ValueError, IndexError):
        return TestResult(status="failed", message="Uploaded tests did not return a valid report")

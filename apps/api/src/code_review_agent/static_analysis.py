"""Isolated, opt-in Ruff diagnostics over imported text."""

import asyncio
import json
import shutil
import tempfile

from .contracts import Candidate


async def ruff_candidates(files):
    executable = shutil.which("ruff")
    if not executable:
        return [], "Ruff unavailable; local rules active"
    results = []
    with tempfile.TemporaryDirectory() as folder:
        for path, file in files.items():
            if file["language"] != "python":
                continue
            try:
                proc = await asyncio.create_subprocess_exec(
                    executable,
                    "check",
                    "--isolated",
                    "--no-cache",
                    "--output-format",
                    "json",
                    "--select",
                    "F821,F823,F841,E722",
                    "--stdin-filename",
                    "source.py",
                    "-",
                    cwd=folder,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.DEVNULL,
                )
                try:
                    stdout, _ = await asyncio.wait_for(
                        proc.communicate(file["content"].encode()), 10
                    )
                except (TimeoutError, asyncio.CancelledError):
                    proc.kill()
                    await proc.wait()
                    raise
                if len(stdout) > 1_000_000 or proc.returncode not in (0, 1):
                    continue
                for item in json.loads(stdout):
                    line = item["location"]["row"]
                    source_lines = file["content"].splitlines()
                    if not 1 <= line <= len(source_lines) or not source_lines[line - 1].strip():
                        continue
                    results.append(
                        Candidate(
                            title=f"Ruff {item['code']}",
                            category="bug"
                            if item["code"] in {"F821", "F823"}
                            else "maintainability",
                            severity="medium",
                            confidence=0.95,
                            file_path=path,
                            start_line=line,
                            end_line=line,
                            quote=source_lines[line - 1],
                            message=item["message"],
                            suggestion="Review the Ruff diagnostic and fix the referenced code.",
                        )
                    )
            except (OSError, TimeoutError, ValueError, KeyError):
                return results, "Ruff degraded; local rules active"
    return results, "Ruff isolated diagnostics"

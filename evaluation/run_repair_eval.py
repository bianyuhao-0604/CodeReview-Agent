"""Reproducible strategy comparison; missing measurements remain null."""

import argparse
import asyncio
import csv
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from statistics import mean

from code_review_agent.contracts import ModelSettings
from code_review_agent.repair import (
    STRATEGIES,
    DockerRunner,
    RepairEngine,
    RepairRequest,
    find_docker,
    scenarios,
    source_snapshot,
    write_snapshot,
)
from code_review_agent.storage import Repository


def summarize(results):
    rows = []
    for strategy in STRATEGIES:
        runs = [r for r in results if r["strategy"] == strategy]
        if not runs:
            continue
        attempted = [r for r in runs if r["state"] not in ("blocked", "cancelled")]
        tested = [
            r["tests"][-1]
            for r in runs
            if r["tests"] and r["tests"][-1]["status"] != "blocked"
        ]
        passed = sum(t["passed"] for t in tested)
        failed = sum(t["failed"] for t in tested)
        verified = sum(r.get("verified", False) for r in runs)
        regressions = [
            t["regression_failed"]
            for t in tested
            if t.get("regression_failed") is not None
            and t["passed"] + t["failed"] == 25
        ]
        usage = [
            r["metrics"]["tokens"]
            for r in runs
            if r["metrics"].get("usage_calls", 0) > 0
        ]
        rows.append(
            {
                "strategy": strategy,
                "runs": len(runs),
                "verified": verified,
                "failed": sum(r["state"] == "failed" for r in runs),
                "blocked": sum(r["state"] == "blocked" for r in runs),
                "cancelled": sum(r["state"] == "cancelled" for r in runs),
                "verification_rate": verified / len(runs),
                "success_rate": verified / len(attempted) if attempted else None,
                "test_pass_rate": passed / (25 * len(tested)) if tested else None,
                "test_execution_rate": (passed + failed) / (25 * len(tested))
                if tested
                else None,
                "regression_rate": sum(x > 0 for x in regressions) / len(regressions)
                if regressions
                else None,
                "mean_seconds": round(mean(r["metrics"]["seconds"] for r in runs), 3),
                "reported_tokens": sum(usage) if usage else None,
                "mean_tool_calls": round(
                    mean(
                        r["metrics"].get("tool_calls", len(r["events"])) for r in runs
                    ),
                    3,
                ),
                "mean_iterations": round(
                    mean(r["metrics"]["iterations"] for r in runs), 3
                ),
                "infrastructure_retries": sum(
                    t.get("infrastructure_retries", 0)
                    for r in runs
                    for t in [r.get("baseline_test", {}), *r["tests"]]
                ),
            }
        )
    return rows


def report(output, results, settings, conditions):
    output.mkdir(parents=True, exist_ok=True)
    (output / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (output / "conditions.json").write_text(
        json.dumps(conditions, indent=2), encoding="utf-8"
    )
    rows = summarize(results)
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    note = f"# Repair benchmark\n\nProvider: {settings.provider} / {settings.model}\n\n"
    note += "| Strategy | Runs | Verified | Failed | Blocked | Cancelled | Verification | Success | Test pass | Test execution | Regression | Mean seconds | Tokens | Mean tools | Mean iterations | Infra retries |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n"
    for row in rows:

        def display(key, row):
            value = row[key]
            return (
                "N/A"
                if value is None
                else f"{value:.1%}"
                if key.endswith("_rate")
                else str(value)
            )

        note += "| " + " | ".join(display(k, row) for k in rows[0]) + " |\n"
    (output / "summary.md").write_text(note, encoding="utf-8")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="270"><rect width="760" height="270" fill="white"/><text x="20" y="28" font-family="Arial" font-size="18">Actual benchmark execution status</text>'
    ]
    for i, row in enumerate(rows):
        y = 50 + i * 44
        x = 130
        svg.append(
            f'<text x="20" y="{y + 20}" font-family="Arial">{row["strategy"]}</text>'
        )
        for k, color in (
            ("verified", "#16866e"),
            ("failed", "#bd4d4d"),
            ("blocked", "#d69a39"),
            ("cancelled", "#64748b"),
        ):
            n = row[k]
            width = n * min(22, 500 / row["runs"])
            if n:
                svg.append(
                    f'<rect x="{x}" y="{y}" width="{width}" height="24" fill="{color}"/><text x="{x + 3}" y="{y + 17}" fill="white" font-family="Arial" font-size="11">{n}</text>'
                )
                x += width
    svg.append(
        '<text x="20" y="250" font-family="Arial" font-size="12" fill="#16866e">Verified</text><text x="110" y="250" font-family="Arial" font-size="12" fill="#bd4d4d">Failed</text><text x="190" y="250" font-family="Arial" font-size="12" fill="#d69a39">Blocked</text><text x="280" y="250" font-family="Arial" font-size="12" fill="#64748b">Cancelled</text></svg>'
    )
    (output / "status.svg").write_text("".join(svg), encoding="utf-8")
    print(note)


async def main(argv=None, settings_override=None, on_progress=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--repair", action="store_true")
    parser.add_argument(
        "--baseline-only", action="store_true", help="Run the clean benchmark in Docker"
    )
    parser.add_argument("--scenario", action="append")
    parser.add_argument("--strategy", choices=STRATEGIES, action="append")
    parser.add_argument("--token-budget", type=int, default=100000)
    parser.add_argument("--time-budget", type=int, default=900)
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--retrieval-top-k", type=int, default=5)
    parser.add_argument("--retrieval-chars", type=int, default=3600)
    parser.add_argument("--concurrency", type=int, choices=(1, 2), default=1)
    parser.add_argument(
        "--resume", action="store_true", help="Resume matching saved conditions"
    )
    parser.add_argument(
        "--run-name",
        choices=(
            "small-output",
            "representative",
            "comparison",
            "reranked",
            "focused",
            "retry",
            "final",
        ),
    )
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    if args.baseline_only:
        with tempfile.TemporaryDirectory(prefix="review-clean-baseline-") as folder:
            write_snapshot(Path(folder), source_snapshot())
            outcome = await DockerRunner().run(Path(folder))
        result = outcome.model_dump_json(indent=2)
        (root / "data").mkdir(exist_ok=True)
        (root / "data/repair-baseline.json").write_text(result, encoding="utf-8")
        print(result)
        if outcome.status != "passed":
            raise SystemExit(1)
        return
    provider = os.environ.get("REVIEW_PROVIDER", "mock")
    settings = settings_override or ModelSettings(
        provider=provider,
        base_url=os.environ.get("REVIEW_BASE_URL", "https://api.openai.com/v1"),
        model=os.environ.get("REVIEW_MODEL", "mock-v1"),
        api_key=os.environ.get("REVIEW_API_KEY", ""),
        max_tokens=int(os.environ.get("REVIEW_MAX_TOKENS", "8192")),
    )
    catalog = scenarios()
    chosen = args.scenario or list(catalog)
    strategies = args.strategy or STRATEGIES
    if any(s not in catalog for s in chosen):
        raise ValueError("Unknown scenario")
    engine = RepairEngine(Repository(":memory:"))
    results = []
    conditions = {
        "provider": settings.provider,
        "model": settings.model,
        "token_budget": args.token_budget,
        "time_budget": args.time_budget,
        "max_iterations": args.iterations,
        "source_hashes": {
            s: hashlib.sha256(
                json.dumps(source_snapshot(catalog[s]), sort_keys=True).encode()
            ).hexdigest()
            for s in chosen
        },
        "strategies": list(strategies),
    }
    output = (
        root
        / "data"
        / (
            (
                "repair-evaluation"
                if settings.provider == "mock"
                else "repair-evaluation-live"
            )
            + ("-" + args.run_name if args.run_name else "")
        )
    )
    conditions["max_output_tokens"] = settings.max_tokens
    conditions["reasoning_mode"] = settings.reasoning_mode
    conditions["reasoning_effort"] = settings.reasoning_effort
    conditions["reasoning_supported"] = settings.reasoning_supported
    conditions["token_limit_field"] = settings.token_limit_field
    conditions["retrieval_top_k"] = args.retrieval_top_k
    conditions["retrieval_chars"] = args.retrieval_chars
    conditions["concurrency"] = args.concurrency
    conditions["docker_backend"] = (
        "wsl" if os.environ.get("REVIEW_DOCKER_WSL_DISTRO") else "native"
    )
    conditions["expected_tests_per_run"] = 25
    conditions["runner_protocol"] = getattr(DockerRunner, "protocol_version", "v1")
    conditions["provider_endpoint_hash"] = hashlib.sha256(
        settings.base_url.encode()
    ).hexdigest()
    conditions["image_ids"] = {}
    docker = find_docker()
    if docker:
        for image in ("code-review-benchmark:local", "mongo:7"):
            try:
                inspect = await asyncio.to_thread(
                    subprocess.run,
                    [*docker, "image", "inspect", "--format", "{{.Id}}", image],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    encoding="utf-8",
                    timeout=20,
                    check=False,
                )
                if inspect.returncode == 0:
                    conditions["image_ids"][image] = inspect.stdout.strip()
            except (OSError, subprocess.TimeoutExpired):
                pass
    output.mkdir(parents=True, exist_ok=True)
    checkpoint = output / "results.json"
    condition_file = output / "conditions.json"
    if args.resume:
        if (
            not condition_file.exists()
            or json.loads(condition_file.read_text(encoding="utf-8")) != conditions
        ):
            raise ValueError("Saved evaluation conditions differ; start a fresh run")
        if checkpoint.exists():
            results = json.loads(checkpoint.read_text(encoding="utf-8"))
    else:
        checkpoint.write_text("[]", encoding="utf-8")
    condition_file.write_text(json.dumps(conditions, indent=2), encoding="utf-8")
    completed = {(r["scenario"], r["strategy"]) for r in results}
    pairs = [(s, strategy) for s in chosen for strategy in strategies]
    semaphore = asyncio.Semaphore(args.concurrency)

    async def run(scenario, strategy):
        async with semaphore:
            rid = engine.start(
                RepairRequest(
                    scenario=scenario,
                    strategy=strategy,
                    token_budget=args.token_budget,
                    time_budget=args.time_budget,
                    max_iterations=args.iterations,
                    retrieval_top_k=args.retrieval_top_k,
                    retrieval_chars=args.retrieval_chars,
                ),
                settings,
            )
            await engine.tasks[rid]
            return engine.get(rid)

    pending = [
        asyncio.create_task(run(scenario, strategy))
        for scenario, strategy in pairs
        if (scenario, strategy) not in completed
    ]
    order = {pair: position for position, pair in enumerate(pairs)}
    try:
        for task in asyncio.as_completed(pending):
            result = await task
            results.append(result)
            results.sort(key=lambda r: order[(r["scenario"], r["strategy"])])
            temporary = checkpoint.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            temporary.replace(checkpoint)
            print(
                f"[{len(results)}/{len(pairs)}] {result['scenario']} {result['strategy']}: {result['state']}",
                flush=True,
            )
            if on_progress:
                on_progress(len(results), len(pairs), result["state"])
    finally:
        for task in pending:
            if not task.done():
                task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
    report(output, results, settings, conditions)
    return results


if __name__ == "__main__":
    asyncio.run(main())

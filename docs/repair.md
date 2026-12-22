# Repair and isolated verification

Repair operates on a temporary Git snapshot of either a version-controlled benchmark injection or a safely imported uploaded project. The original project is never changed. Hidden benchmark acceptance tests, expected failure names and reference edits are not included in model context. Only source snippets and sanitized test observations are sent.

## Execution

```mermaid
flowchart TD
  A[Request / fixed scenario] --> B[Snapshot and initial acceptance]
  B --> C[Planner]
  C --> D[Mixed RAG / task rerank]
  D --> E[Diagnosis]
  E --> F[Structured edits]
  F --> G[Path / unique context validation]
  G --> H[Fixed isolation runner]
  H --> I{Acceptance + regression}
  I -->|passed and initial defect detected| J[Verified benchmark]
  I -->|failure and budget remains| E
  I -->|environment missing| K[Blocked]
  I -->|budget exhausted| L[Failed]
  J --> M[Report and unified diff]
  K --> M
  L --> M
```

Direct and RAG permit one attempt. ReAct and multi-agent permit feedback-driven attempts. Multi-agent adds planner and diagnostic calls, with serialized diagnosis for loopback providers because a single local model cannot safely process competing requests. Remote providers may run independent diagnoses concurrently. Repair context is bounded; retrieved snippets retain actual path and line ranges. Completed benchmark verification requires an expected failure in the initial run and positive, zero-failure final test counts.

## Isolation

Build from the repository root:

```sh
docker pull mongo:7
docker pull python:3.12-slim
docker build -f evaluation/Dockerfile -t code-review-benchmark:local .
```

Benchmark runner creates a unique internal network and disposable MongoDB container with no published port. The test runner uses a read-only root, read-only input mount, bounded temporary storage, dropped capabilities, no-new-privileges, CPU/memory/pid limits and fixed commands. Each run removes only its own containers and network. Fixtures use fixed test accounts and task timestamps in the disposable database; cleanup resets the database. No production URL or API Key is passed into test containers. Database tool observations are fixed counts from executed fixtures; no arbitrary database query is supported.

Uploaded projects with only Python source and unittest test files use python:3.12-slim, no network, a non-root user, read-only source and fixed discovery. Other projects produce candidate diffs when possible and report blocked for unsupported testing. User-supplied tests may pass without independently proving the natural-language task; uploaded state completed explicitly differs from benchmark verified. Original source and recognized tests remain protected.

On Windows, Docker Desktop or a WSL 2 Docker Engine can execute this profile. Set `REVIEW_DOCKER_WSL_DISTRO=Ubuntu` explicitly when using the latter; the runner invokes Docker via WSL and translates local Windows drive paths to `/mnt/<drive>/...`. See [Windows isolation setup](windows-isolation.md) for measured local results. The isolated acceptance outcomes are recorded separately from database connectivity checks.

## Reproduction

```sh
uv run --project apps/api python evaluation/evaluate_retrieval.py
uv run --project apps/api python evaluation/run_eval.py --repair
node evaluation/verify_trusted_fixtures.mjs
```

The last script runs only repository-owned baseline code and fixed defect injections, never generated patches or uploaded source. Its local results do not establish container repair verification.


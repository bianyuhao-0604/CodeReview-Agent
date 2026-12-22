# Repair platform

The repair workflow operates on benchmark source snapshots rather than the original repository. Each scenario declares a defect injection and task; hidden acceptance tests are outside the snapshot. The repair engine builds an in-memory RAG index, uses the configured existing provider to generate structured actions, validates exact context edits, writes only allowlisted source files, generates a unified diff, and calls a fixed Docker runner. The Mock agent uses deterministic source-pattern transformations.

Docker must be available and the trusted runner image built before execution:

```sh
docker build -f evaluation/Dockerfile -t code-review-benchmark:local .
```

The runner image is built from locked dependencies and trusted acceptance checks. It runs with no network, dropped capabilities, read-only root, limited CPU/memory/pids, temporary working directories and a read-only source mount. No credentials or host Docker socket are mounted. If unavailable, the repair result is blocked; no host execution fallback is used. Do not deploy publicly; container security is not equivalent to a dedicated hostile-code VM.

The workbench exposes task selection, four strategies, bounded iterations, token budget, SSE timeline, test status and patch/report downloads. Model calls reuse existing API protocols. Direct and RAG use one attempt; ReAct and multi-agent permit feedback-driven iteration. Multi-agent adds planning and diagnosis calls for real providers.

Limitations: current benchmark is restricted to four deterministic scenario injections. The Docker acceptance suite validates source-domain functions and a Playwright mobile/edit workflow with intercepted API responses. Baseline MongoDB integration remains a separate disposable database test. Model tokens are reported when the provider supplies usage; conservative byte-based estimated budget is tracked separately. Mock results measure workflow mechanics, not LLM effectiveness.



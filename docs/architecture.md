# Architecture

FastAPI routes coordinate SQLite repositories, ingestion, RAG and the asynchronous review engine. React uses REST and SSE with polling fallback. Review state and event history are persisted, and interrupted tasks are marked failed at restart. Project deletion cancels active tasks and cascades storage deletion.


## Repair workflow
Planner → Retrieval (existing SQLite RAG) → parallel Diagnosis → structured patch action → validated isolated Git snapshot → Docker Test Agent → Verifier → Reporter. The original review workflow and session model settings are retained.

The v0.4 repair flow supports 20 benchmark fixtures and uploaded snapshots. RAG reranks task-related snippets with a per-file context allocation. Docker verification runs initial defect acceptance, revised acceptance and regression checks against a disposable Mongo test service, with a bounded readiness retry. The Python uploaded runner uses an offline fixed unittest command. Both isolation profiles were executed on the Windows WSL 2 Docker Engine. The single-port local_app serves compiled React assets and API routes; the real-model batch reuses the session configuration and advances to the 80-trial comparison only after a verified four-strategy pilot.

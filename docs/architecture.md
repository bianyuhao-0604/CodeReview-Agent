# Architecture

FastAPI routes coordinate SQLite repositories, ingestion, RAG and the asynchronous review engine. React uses REST and SSE with polling fallback. Review state and event history are persisted, and interrupted tasks are marked failed at restart. Project deletion cancels active tasks and cascades storage deletion.


## Repair workflow
Planner → Retrieval (existing SQLite RAG) → parallel Diagnosis → structured patch action → validated isolated Git snapshot → Docker Test Agent → Verifier → Reporter. The original review workflow and session model settings are retained.

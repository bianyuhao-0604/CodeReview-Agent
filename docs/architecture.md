# Architecture

FastAPI routes coordinate SQLite repositories, ingestion, RAG and the asynchronous review engine. React uses REST and SSE with polling fallback. Review state and event history are persisted, and interrupted tasks are marked failed at restart. Project deletion cancels active tasks and cascades storage deletion.


# Embedded hybrid retrieval

Use SQLite FTS5 and persisted token vectors to avoid a separate vector database. Exact cosine search is suitable for bounded local projects; sqlite-vec computes cosine distances when the extension loads; Python computes them otherwise.



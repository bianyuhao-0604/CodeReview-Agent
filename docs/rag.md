# Retrieval

Tree-sitter top-level symbols are chunked in overlapping line windows, with text fallback on parser failures. The hash-token embedding is normalized to 128 dimensions. FTS5 BM25 and cosine retrieval are combined via reciprocal rank fusion (k=60). Scores are normalized for display and are not probabilities. Content hashes identify chunks and permit incremental removal and insertion. Repair retrieval selects task-relevant windows inside long chunks while preserving source offsets and the bounded context budget.


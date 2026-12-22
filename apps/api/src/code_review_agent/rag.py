import hashlib
import importlib
import json
import math
import re
from collections import Counter, defaultdict

DIMENSION = 128
MODEL = "hash-token-v1"


def embed(text):
    vector = [0.0] * DIMENSION
    for token, count in Counter(re.findall(r"[a-zA-Z_][a-zA-Z_0-9]*", text.lower())).items():
        index = int(hashlib.sha256(token.encode()).hexdigest()[:8], 16) % DIMENSION
        vector[index] += count
    norm = math.sqrt(sum(x * x for x in vector)) or 1
    return [x / norm for x in vector]


def chunks(file):
    lines = file["content"].splitlines()
    symbols = []
    language = file["language"]
    try:
        from tree_sitter import Language, Parser

        grammar = importlib.import_module("tree_sitter_" + language)
        loader = grammar.language_typescript if language == "typescript" else grammar.language
        parser = Parser(Language(loader()))
        root = parser.parse(file["content"].encode()).root_node
        if root.has_error:
            raise ValueError("parse error")
        for node in root.named_children:
            name = node.child_by_field_name("name")
            symbols.append(
                (
                    node.start_point.row,
                    node.end_point.row + 1,
                    name.text.decode() if name else node.type,
                )
            )
        if not symbols:
            raise ValueError("no symbols")
    except (ImportError, AttributeError, ValueError, TypeError):
        symbols = [(0, len(lines), "text")]
    for start, end, symbol in symbols:
        for pos in range(start, end, 65):
            finish = min(end, pos + 80)
            content = "\n".join(lines[pos:finish])
            if content.strip():
                cid = hashlib.sha256(
                    f"{file['project_id']}:{file['path']}:{pos}:{content}:{MODEL}".encode()
                ).hexdigest()
                yield {
                    "id": cid,
                    "project_id": file["project_id"],
                    "file_path": file["path"],
                    "language": language,
                    "symbol": symbol,
                    "start_line": pos + 1,
                    "end_line": finish,
                    "content": content,
                    "vector": json.dumps(embed(content)),
                }
            if finish == end:
                break


def index(repo, pid):
    repo.project(pid)
    current = {c["id"]: c for f in repo.files(pid) for c in chunks(f)}
    existing = {r[0] for r in repo.db.execute("SELECT id FROM chunks WHERE project_id=?", (pid,))}
    with repo.db:
        for cid in existing - current.keys():
            repo.db.execute("DELETE FROM chunks WHERE id=?", (cid,))
            repo.db.execute("DELETE FROM chunk_fts WHERE id=?", (cid,))
        for cid in sorted(
            current.keys() - existing,
            key=lambda cid: (
                current[cid]["file_path"],
                current[cid]["start_line"],
                current[cid]["symbol"],
            ),
        ):
            c = current[cid]
            repo.db.execute("INSERT INTO chunks VALUES(?,?,?,?,?,?,?,?,?)", tuple(c.values()))
            repo.db.execute("INSERT INTO chunk_fts VALUES(?,?,?)", (cid, pid, c["content"]))
    return {
        "chunks": len(current),
        "added": len(current.keys() - existing),
        "model": MODEL,
        "dimension": DIMENSION,
        "degraded": any(c["symbol"] == "text" for c in current.values()),
    }


def retrieve(repo, pid, query, exclude="", top_k=5):
    rows = {
        r["id"]: dict(r)
        for r in repo.db.execute("SELECT * FROM chunks WHERE project_id=?", (pid,))
        if r["id"] != exclude
    }
    tokens = list(dict.fromkeys(re.findall(r"[A-Za-z_][A-Za-z_0-9]*", query)))[:30]
    lexical = []
    if tokens:
        lexical = [
            r[0]
            for r in repo.db.execute(
                "SELECT id FROM chunk_fts WHERE chunk_fts MATCH ? AND project_id=? ORDER BY bm25(chunk_fts), rowid LIMIT 40",
                (" OR ".join('"' + t + '"' for t in tokens), pid),
            )
            if r[0] in rows
        ]
    q = embed(query)
    if repo.vector_extension:
        vector = [
            r[0]
            for r in repo.db.execute(
                "SELECT id FROM chunks WHERE project_id=? AND id<>? ORDER BY vec_distance_cosine(vector,?), file_path, start_line LIMIT 40",
                (pid, exclude, json.dumps(q)),
            )
        ]
    else:
        vector = sorted(
            rows,
            key=lambda cid: (
                -sum(a * b for a, b in zip(q, json.loads(rows[cid]["vector"]))),
                rows[cid]["file_path"],
                rows[cid]["start_line"],
            ),
        )[:40]
    scores = defaultdict(float)
    methods = defaultdict(list)
    for method, ranking in (("bm25", lexical), ("vector", vector)):
        for rank, cid in enumerate(ranking, 1):
            scores[cid] += 1 / (60 + rank)
            methods[cid].append(method)
    return [
        {
            **{
                k: rows[cid][k]
                for k in ("file_path", "language", "symbol", "start_line", "end_line")
            },
            "chunk_id": cid,
            "snippet": rows[cid]["content"][:3000],
            "score": round(scores[cid] * 30.5, 5),
            "retrieval_methods": methods[cid],
        }
        for cid in sorted(
            scores, key=lambda cid: (-scores[cid], rows[cid]["file_path"], rows[cid]["start_line"])
        )[:top_k]
    ]

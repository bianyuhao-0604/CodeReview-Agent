import json
import os
import sqlite3
import uuid
from pathlib import Path


class Repository:
    def __init__(self, path: Path | str):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.vector_extension = False
        try:
            import sqlite_vec  # type: ignore[import-untyped]

            self.db.enable_load_extension(True)
            sqlite_vec.load(self.db)
            self.vector_extension = True
        except (ImportError, AttributeError, sqlite3.Error):
            pass
        finally:
            try:
                self.db.enable_load_extension(False)
            except (AttributeError, sqlite3.Error):
                pass
        self.db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, name TEXT, skipped TEXT);
        CREATE TABLE IF NOT EXISTS files(project_id TEXT REFERENCES projects ON DELETE CASCADE,
            path TEXT, language TEXT, content TEXT, hash TEXT, lines INTEGER,
            PRIMARY KEY(project_id,path));
        CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects ON DELETE CASCADE,
            state TEXT, result TEXT);
        CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects ON DELETE CASCADE,
            file_path TEXT, language TEXT, symbol TEXT, start_line INTEGER, end_line INTEGER,
            content TEXT, vector TEXT);
        CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts USING fts5(id UNINDEXED, project_id UNINDEXED, content);
        """)
        self.db.execute(
            "UPDATE reviews SET state='failed' WHERE state NOT IN ('completed','failed','cancelled')"
        )
        self.db.commit()

    def create(self, name, files, skipped):
        if not files:
            raise ValueError("没有可检查的源文件")
        pid = uuid.uuid4().hex
        with self.db:
            self.db.execute("INSERT INTO projects VALUES(?,?,?)", (pid, name, json.dumps(skipped)))
            self.db.executemany(
                "INSERT INTO files VALUES(?,?,?,?,?,?)",
                [
                    (pid, f["path"], f["language"], f["content"], f["hash"], f["lines"])
                    for f in files
                ],
            )
        return self.project(pid)

    def files(self, pid):
        return [
            dict(row)
            for row in self.db.execute(
                "SELECT * FROM files WHERE project_id=? ORDER BY path", (pid,)
            )
        ]

    def project(self, pid):
        row = self.db.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
        if not row:
            raise KeyError(pid)
        files = self.files(pid)
        languages = {}
        for f in files:
            languages[f["language"]] = languages.get(f["language"], 0) + 1
        return {
            "id": pid,
            "name": row["name"],
            "languages": languages,
            "file_count": len(files),
            "skipped": json.loads(row["skipped"]),
            "reviews": [
                dict(r)
                for r in self.db.execute(
                    "SELECT id,state FROM reviews WHERE project_id=? ORDER BY rowid DESC", (pid,)
                )
            ],
        }

    def projects(self):
        return [
            self.project(row[0])
            for row in self.db.execute("SELECT id FROM projects ORDER BY rowid DESC")
        ]

    def delete(self, pid):
        self.project(pid)
        with self.db:
            self.db.execute("DELETE FROM chunk_fts WHERE project_id=?", (pid,))
            self.db.execute("DELETE FROM projects WHERE id=?", (pid,))

    def save_review(self, rid, pid, state, result):
        with self.db:
            self.db.execute(
                "INSERT INTO reviews VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET state=excluded.state,result=excluded.result",
                (rid, pid, state, json.dumps(result, ensure_ascii=False)),
            )

    def review(self, rid):
        row = self.db.execute("SELECT * FROM reviews WHERE id=?", (rid,)).fetchone()
        if not row:
            raise KeyError(rid)
        return {
            "id": rid,
            "project_id": row["project_id"],
            "state": row["state"],
            **json.loads(row["result"]),
        }


def default_repository():
    path = Path(os.environ.get("REVIEW_DATA_DIR", "data"))
    path.mkdir(parents=True, exist_ok=True)
    return Repository(path / "review.sqlite3")

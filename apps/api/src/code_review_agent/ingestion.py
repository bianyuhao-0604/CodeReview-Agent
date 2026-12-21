import hashlib
import io
import re
import stat
import zipfile
from pathlib import PurePosixPath

MAX_ARCHIVE = 10 * 1024 * 1024
MAX_TOTAL = 30 * 1024 * 1024
MAX_FILES = 1000
MAX_FILE = 500_000
LANGUAGES = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".go": "go",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".rs": "rust",
    ".php": "php",
    ".rb": "ruby",
}
STRUCTURED = {"python", "javascript", "typescript", "java", "go"}
EXCLUDED = {".git", "node_modules", "dist", "build", "__pycache__", ".venv", "vendor"}


def safe_path(name: str) -> str:
    parts = name.replace("\\", "/").split("/")
    if any(
        p in {"", ".", ".."} or ":" in p or p.endswith((".", " ")) or "\x00" in p for p in parts
    ):
        raise ValueError("不安全的文件路径")
    return "/".join(parts)


def source_file(path: str, raw: bytes) -> tuple[dict | None, str]:
    path = safe_path(path)
    p = PurePosixPath(path)
    if any(x.lower() in EXCLUDED or x.lower().startswith(".env") for x in p.parts):
        return None, "内置排除规则"
    if p.suffix.lower() not in LANGUAGES:
        return None, "不支持的扩展名或敏感文件"
    if len(raw) > MAX_FILE:
        return None, "文件过大"
    try:
        content = raw.decode("utf-8-sig")
        if "\x00" in content:
            raise UnicodeError()
    except UnicodeError:
        return None, "非 UTF-8 文本"
    content = re.sub(
        r'(?i)((?:api[_-]?key|password|secret|token)\s*[:=]\s*["\'])([^"\'\r\n]+)',
        lambda m: m[1] + "[REDACTED]",
        content,
    )
    content = re.sub(
        r"-----BEGIN [^-\n]+PRIVATE KEY-----[\s\S]*?-----END [^-\n]+PRIVATE KEY-----",
        lambda m: "\n".join("[REDACTED]" for _ in m[0].splitlines()),
        content,
    )
    return {
        "path": path,
        "language": LANGUAGES[p.suffix.lower()],
        "content": content,
        "hash": hashlib.sha256(content.encode()).hexdigest(),
        "lines": len(content.splitlines()),
    }, ""


def import_zip(raw: bytes) -> tuple[list[dict], list[dict]]:
    if len(raw) > MAX_ARCHIVE:
        raise ValueError("ZIP 超过 10 MB")
    files, skipped = [], []
    seen = set()
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_FILES or sum(x.file_size for x in entries) > MAX_TOTAL:
                raise ValueError("ZIP 文件数量或解压体积超限")
            ignore_rules = []
            from pathspec import GitIgnoreSpec

            for item in entries:
                if (
                    item.filename.endswith(".gitignore")
                    and item.file_size <= 50_000
                    and not item.is_dir()
                ):
                    ignore_path = safe_path(item.filename)
                    parent = str(PurePosixPath(ignore_path).parent)
                    ignore_rules.append(
                        (
                            parent,
                            GitIgnoreSpec.from_lines(
                                archive.read(item).decode("utf-8", errors="replace").splitlines()
                            ),
                        )
                    )
            for item in entries:
                path = safe_path(item.filename.rstrip("/"))
                mode = stat.S_IFMT(item.external_attr >> 16)
                if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise ValueError("ZIP 包含链接或特殊文件")
                if item.is_dir():
                    continue
                if path.casefold() in seen:
                    raise ValueError("ZIP 包含重复路径")
                seen.add(path.casefold())
                if item.file_size > 100 * max(1, item.compress_size):
                    raise ValueError("ZIP 压缩比超限")
                if item.file_size > MAX_FILE:
                    skipped.append({"path": path, "reason": "文件过大"})
                    continue
                ignored = any(
                    spec.match_file(path if parent == "." else path[len(parent) + 1 :])
                    for parent, spec in ignore_rules
                    if parent == "." or path.startswith(parent + "/")
                )
                if ignored:
                    skipped.append({"path": path, "reason": ".gitignore"})
                    continue
                file, reason = source_file(path, archive.read(item))
                if file:
                    files.append(file)
                else:
                    skipped.append({"path": path, "reason": reason})
    except (zipfile.BadZipFile, RuntimeError) as exc:
        raise ValueError("无法读取 ZIP") from exc
    return files, skipped

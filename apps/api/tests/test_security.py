import io
import stat
import zipfile

import pytest

from code_review_agent.ingestion import import_zip


def zipped(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for path, content in entries:
            z.writestr(path, content)
    return data.getvalue()


@pytest.mark.parametrize(
    "path", ["/absolute.py", "C:/evil.py", "a/../../evil.py", "a\\..\\evil.py"]
)
def test_paths(path):
    with pytest.raises(ValueError):
        import_zip(zipped([(path, "pass")]))


def test_symlink():
    item = zipfile.ZipInfo("link.py")
    item.create_system = 3
    item.external_attr = (stat.S_IFLNK | 0o777) << 16
    with pytest.raises(ValueError):
        import_zip(zipped([(item, "target")]))


def test_excludes():
    files, skipped = import_zip(
        zipped(
            [
                (".gitignore", "ignored.py"),
                ("ignored.py", "pass"),
                ("good.py", "pass"),
                (".env", "TOKEN=example"),
                ("node_modules/a.js", "pass"),
                ("binary.py", b"\x00"),
            ]
        )
    )
    assert [f["path"] for f in files] == ["good.py"]
    assert len(skipped) == 5

import pytest

from code_review_agent.ingestion import source_file
from code_review_agent.rag import chunks


@pytest.mark.parametrize(
    "path,code",
    [
        ("test.py", "def foo():\n    return 1"),
        ("test.js", "function foo() { return 1; }"),
        ("test.ts", "function foo(): number { return 1; }"),
        ("Test.java", "class Test { int foo() { return 1; } }"),
        ("test.go", "package demo\nfunc foo() int { return 1 }"),
    ],
)
def test_structured(path, code):
    f, _ = source_file(path, code.encode())
    result = list(chunks({**f, "project_id": "test"}))
    assert result
    assert any(c["symbol"] != "text" for c in result)
    assert all(1 <= c["start_line"] <= c["end_line"] <= len(code.splitlines()) for c in result)

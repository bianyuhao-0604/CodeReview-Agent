import asyncio
import json

import httpx
import pytest

from code_review_agent.contracts import ModelSettings
from code_review_agent.model_catalog import PRESETS
from code_review_agent.provider_http import ProviderError
from code_review_agent.providers import provider_for

ANSWER = '{"findings":[]}'


def config(provider, **kwargs):
    return ModelSettings(
        provider=provider,
        model="sample-model",
        base_url="https://example.invalid/v1",
        api_key="test-key",
        **kwargs,
    )


def capture(monkeypatch, response, seen):
    client = httpx.AsyncClient

    def handler(request):
        seen.append((request, json.loads(request.content) if request.content else None))
        return response

    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(handler), **kw)
    )


@pytest.mark.parametrize(
    "provider,endpoint,header,response,mode,expected",
    [
        (
            "openai_compatible",
            "/v1/chat/completions",
            "authorization",
            {"choices": [{"message": {"content": ANSWER, "reasoning_content": "secret thought"}}]},
            "effort",
            {"reasoning_effort": "high"},
        ),
        (
            "openai_responses",
            "/v1/responses",
            "authorization",
            {
                "output": [
                    {"type": "reasoning", "summary": [{"text": "secret thought"}]},
                    {"type": "message", "content": [{"type": "output_text", "text": ANSWER}]},
                ]
            },
            "effort",
            {"reasoning": {"effort": "high"}, "store": False},
        ),
        (
            "anthropic",
            "/v1/messages",
            "x-api-key",
            {
                "content": [
                    {"type": "thinking", "thinking": "secret thought"},
                    {"type": "text", "text": ANSWER},
                ]
            },
            "claude_adaptive",
            {"thinking": {"type": "adaptive"}, "output_config": {"effort": "high"}},
        ),
        (
            "gemini",
            "/v1/models/sample-model:generateContent",
            "x-goog-api-key",
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [{"thought": True, "text": "secret thought"}, {"text": ANSWER}]
                        }
                    }
                ]
            },
            "gemini_level",
            {
                "generationConfig": {
                    "maxOutputTokens": 8192,
                    "responseMimeType": "application/json",
                    "thinkingConfig": {"thinkingLevel": "HIGH"},
                }
            },
        ),
    ],
)
def test_protocols(monkeypatch, provider, endpoint, header, response, mode, expected):
    seen = []
    capture(monkeypatch, httpx.Response(200, json=response), seen)
    setting = config(provider, reasoning_mode=mode, reasoning_effort="high")
    outcome = asyncio.run(provider_for(setting).complete(setting, "bug", {}, []))
    assert outcome == []
    request, body = seen[0]
    assert request.url.path == endpoint
    assert "test-key" in request.headers[header]
    assert "test-key" not in str(request.url)
    for key, value in expected.items():
        assert body[key] == value
    if provider == "anthropic":
        assert request.headers["anthropic-version"] == "2023-06-01"
    assert "tools" not in body


@pytest.mark.parametrize(
    "mode,provider,expected",
    [
        (
            "deepseek",
            "openai_compatible",
            {"thinking": {"type": "enabled"}, "reasoning_effort": "high"},
        ),
        ("qwen_budget", "openai_compatible", {"enable_thinking": True, "thinking_budget": 4096}),
        ("thinking_toggle", "openai_compatible", {"enable_thinking": True}),
        ("claude_budget", "anthropic", {"thinking": {"type": "enabled", "budget_tokens": 4096}}),
        (
            "gemini_budget",
            "gemini",
            {
                "generationConfig": {
                    "maxOutputTokens": 8192,
                    "responseMimeType": "application/json",
                    "thinkingConfig": {"thinkingBudget": 4096},
                }
            },
        ),
    ],
)
def test_reasoning_modes(mode, provider, expected):
    setting = config(provider, reasoning_effort="medium", reasoning_mode=mode)
    _, body = provider_for(setting).build(setting, "test")
    for key, value in expected.items():
        assert body[key] == value


@pytest.mark.parametrize("preset", [p for p in PRESETS if p.provider == "openai_compatible"])
def test_all_compatible_presets(preset):
    setting = ModelSettings(
        provider=preset.provider,
        base_url=preset.base_url,
        model="custom/model",
        api_key="test-key",
        token_limit_field=preset.token_limit_field,
    )
    path, body = provider_for(setting).build(setting, "test")
    assert path == "/chat/completions"
    assert body["model"] == "custom/model"
    assert body[preset.token_limit_field] == 8192
    assert "reasoning_effort" not in body


@pytest.mark.parametrize(
    "status,retryable",
    [(400, False), (401, False), (403, False), (404, False), (429, True), (503, True)],
)
def test_safe_errors(monkeypatch, status, retryable):
    capture(monkeypatch, httpx.Response(status, text="test-key bad request"), [])
    setting = config("openai_compatible")
    with pytest.raises(ProviderError) as err:
        asyncio.run(provider_for(setting).complete(setting, "bug", {}, []))
    assert err.value.retryable == retryable
    assert "test-key" not in str(err.value)
    assert str(status) in str(err.value)


def test_local_no_key(monkeypatch):
    seen = []
    capture(
        monkeypatch, httpx.Response(200, json={"choices": [{"message": {"content": ANSWER}}]}), seen
    )
    setting = ModelSettings(
        provider="openai_compatible", base_url="http://127.0.0.1:11434/v1", model="local"
    )
    assert asyncio.run(provider_for(setting).complete(setting, "bug", {}, [])) == []
    assert "authorization" not in seen[0][0].headers


@pytest.mark.parametrize(
    "provider,response,expected",
    [
        (
            "openai_compatible",
            {"data": [{"id": "model-b"}, {"id": "model-a"}]},
            ["model-a", "model-b"],
        ),
        ("anthropic", {"data": [{"id": "claude-test"}]}, ["claude-test"]),
        (
            "gemini",
            {
                "models": [
                    {
                        "name": "models/gemini-test",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {"name": "models/embedding", "supportedGenerationMethods": ["embedContent"]},
                ]
            },
            ["gemini-test"],
        ),
    ],
)
def test_model_list(monkeypatch, provider, response, expected):
    seen = []
    capture(monkeypatch, httpx.Response(200, json=response), seen)
    setting = config(provider)
    assert asyncio.run(provider_for(setting).list_models(setting)) == {"models": expected}
    assert seen[0][0].method == "GET"
    assert seen[0][0].url.path == "/v1/models"


def test_bad_json_redacted(monkeypatch):
    capture(
        monkeypatch,
        httpx.Response(200, json={"choices": [{"message": {"content": "test-key"}}]}),
        [],
    )
    setting = config("openai_compatible")
    with pytest.raises(ProviderError) as error:
        asyncio.run(provider_for(setting).complete(setting, "bug", {}, []))
    assert "test-key" not in str(error.value)


@pytest.mark.parametrize(
    "provider", ["openai_compatible", "openai_responses", "anthropic", "gemini"]
)
def test_adapter_review_engine(monkeypatch, provider):
    from code_review_agent.ingestion import source_file
    from code_review_agent.review import ReviewEngine
    from code_review_agent.storage import Repository

    client = httpx.AsyncClient

    def handler(request):
        body = json.loads(request.content)
        if provider == "openai_compatible":
            prompt = body["messages"][-1]["content"]
        elif provider == "openai_responses":
            prompt = body["input"]
        elif provider == "anthropic":
            prompt = body["messages"][0]["content"]
        else:
            prompt = body["contents"][0]["parts"][0]["text"]
        category = json.loads(prompt)["category"]
        items = []
        if category == "bug":
            items = [
                {
                    "title": "Missing return",
                    "category": "bug",
                    "severity": "medium",
                    "confidence": 0.8,
                    "file_path": "sample.py",
                    "start_line": 1,
                    "end_line": 1,
                    "quote": "def sample():",
                    "message": "Example contract finding",
                    "suggestion": "Review return value",
                }
            ]
        text = json.dumps({"findings": items})
        responses = {
            "openai_compatible": {"choices": [{"message": {"content": text}}]},
            "openai_responses": {
                "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}]
            },
            "anthropic": {"content": [{"type": "text", "text": text}]},
            "gemini": {"candidates": [{"content": {"parts": [{"text": text}]}}]},
        }
        return httpx.Response(200, json=responses[provider])

    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(handler), **kw)
    )

    async def work():
        repository = Repository(":memory:")
        file, _ = source_file("sample.py", b"def sample():\n    pass")
        project = repository.create("test", [file], [])
        engine = ReviewEngine(repository)
        rid = engine.start(project["id"], config(provider))
        await engine.tasks[rid]
        review = repository.review(rid)
        assert review["state"] == "completed"
        assert not review["failures"]
        assert review["provider"] == provider
        assert any(
            f["title"] == "Missing return" and "bug_review" in f["agents"]
            for f in review["findings"]
        )
        assert "test-key" not in json.dumps(review)

    asyncio.run(work())

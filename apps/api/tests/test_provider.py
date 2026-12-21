import asyncio

import httpx

from code_review_agent.contracts import ModelSettings
from code_review_agent.providers import OpenAICompatibleProvider


def test_contract(monkeypatch):
    real_client = httpx.AsyncClient
    requests = []

    def handle(request):
        import json

        requests.append(json.loads(request.content))
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer test-key"
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"findings":[]}'}}]})

    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(handle), **kw)
    )

    async def work():
        provider = OpenAICompatibleProvider()
        config = ModelSettings(
            provider="openai_compatible",
            model="example",
            base_url="https://example.invalid/v1",
            api_key="test-key",
            reasoning_effort="high",
        )
        await provider.complete(config, "bug", {}, [])
        config.reasoning_supported = True
        await provider.complete(config, "bug", {}, [])

    asyncio.run(work())
    assert "reasoning_effort" not in requests[0]
    assert requests[1]["reasoning_effort"] == "high"
    assert requests[0]["model"] == "example"

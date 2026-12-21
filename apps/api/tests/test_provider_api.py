from fastapi.testclient import TestClient

from code_review_agent.main import create_app
from code_review_agent.storage import Repository


def test_session_model_switch_and_local():
    with TestClient(create_app(Repository(":memory:"))) as client:
        presets = client.get("/api/v1/providers/presets").json()
        assert len(presets) >= 20
        assert {"openai_compatible", "openai_responses", "anthropic", "gemini"} <= {
            p["provider"] for p in presets
        }
        response = client.put(
            "/api/v1/session/model-settings",
            json={
                "provider": "anthropic",
                "base_url": "https://api.anthropic.com/v1",
                "model": "claude-test",
                "api_key": "test-key",
                "reasoning_mode": "claude_adaptive",
                "reasoning_effort": "medium",
            },
        )
        assert response.status_code == 200
        assert response.json()["configured"]
        assert "test-key" not in response.text
        other = client.put(
            "/api/v1/session/model-settings",
            json={
                "provider": "gemini",
                "base_url": "https://generativelanguage.googleapis.com/v1beta",
                "model": "gemini-test",
            },
        )
        assert not other.json()["configured"]
        assert client.post("/api/v1/providers/test").status_code == 400
        local = client.put(
            "/api/v1/session/model-settings",
            json={
                "provider": "openai_compatible",
                "base_url": "http://127.0.0.1:11434/v1",
                "model": "local",
            },
        )
        assert local.status_code == 200
        assert not local.json()["requires_key"]
        bad = client.put(
            "/api/v1/session/model-settings",
            json={
                "provider": "openai_compatible",
                "base_url": "http://example.invalid/v1",
                "model": "remote",
            },
        )
        assert bad.status_code == 400
        assert client.get("/api/v1/session/model-settings").json()["model"] == "local"


def test_mock_model_discovery():
    with TestClient(create_app(Repository(":memory:"))) as client:
        assert client.get("/api/v1/providers/models").json() == {"models": ["mock-v1"]}

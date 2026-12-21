import time

from fastapi.testclient import TestClient

from code_review_agent.main import create_app
from code_review_agent.storage import Repository


def test_api_flow():
    with TestClient(create_app(Repository(":memory:"))) as client:
        assert client.get("/health").json()["status"] == "ok"
        p = client.post("/api/v1/projects/demo").json()
        assert p["file_count"] >= 4
        rid = client.post("/api/v1/reviews", json={"project_id": p["id"]}).json()["id"]
        for _ in range(100):
            result = client.get("/api/v1/reviews/" + rid).json()
            if result["state"] in ("completed", "failed", "cancelled"):
                break
            time.sleep(0.05)
        assert result["state"] == "completed", result
        assert result["findings"]
        assert client.get("/api/v1/reviews/" + rid + "/export?format=md").status_code == 200
        assert client.delete("/api/v1/projects/" + p["id"]).status_code == 200


def test_credentials():
    with TestClient(create_app(Repository(":memory:"))) as client:
        r = client.put("/api/v1/session/model-settings", json={"api_key": "fake-secret"})
        assert "fake-secret" not in r.text
        assert client.get("/api/v1/session/model-settings").json()["configured"]
        client.delete("/api/v1/session/credentials")
        assert not client.get("/api/v1/session/model-settings").json()["configured"]


def test_invalid_key_does_not_echo():
    with TestClient(create_app(Repository(":memory:"))) as client:
        secret = "private-key" * 500
        response = client.put("/api/v1/session/model-settings", json={"api_key": secret})
        assert response.status_code == 422
        assert secret not in response.text

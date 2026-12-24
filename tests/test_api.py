from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "application": "CodePilot"}


def test_project_info_endpoint() -> None:
    response = client.get("/api/v1/project")

    assert response.status_code == 200
    payload = response.json()
    assert payload["name"] == "CodePilot"
    assert payload["status"] == "prototype"


def test_dashboard_is_served_at_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "Execution-guided software repair lab" in response.text

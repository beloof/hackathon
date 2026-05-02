from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_root_returns_service_status():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "Memory Constellations Backend"
    assert data["status"] == "operational"


def test_health_endpoint_returns_json():
    response = client.get("/health")
    assert response.status_code in (200, 503)
    assert "status" in response.json()

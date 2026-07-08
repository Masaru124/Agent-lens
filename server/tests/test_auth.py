from unittest.mock import patch
from fastapi.testclient import TestClient

def test_health_check_unauthenticated(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "agentlens-server"}

def test_traces_unauthenticated(client: TestClient):
    response = client.post("/api/v1/traces", json={})
    assert response.status_code == 401
    assert "Missing X-API-Key" in response.json()["detail"]

def test_traces_invalid_key(client: TestClient):
    response = client.post(
        "/api/v1/traces", 
        json={},
        headers={"X-API-Key": "invalid_key"}
    )
    assert response.status_code == 401
    assert "Invalid X-API-Key" in response.json()["detail"]

@patch("agentlens.api.routes.traces.redis_client")
def test_traces_valid_master_key(mock_redis, client: TestClient):
    mock_redis.rpush.return_value = 1
    
    trace_payload = {
        "batch": [
            {
                "trace_id": "84c8a245-a7b8-4d51-86d1-678c772cbcfd",
                "name": "test_agent",
                "start_time": "2026-07-08T00:00:00.000Z",
                "end_time": "2026-07-08T00:00:05.000Z",
                "spans": []
            }
        ]
    }
    
    response = client.post(
        "/api/v1/traces",
        json=trace_payload,
        headers={"X-API-Key": "al_pk_default_key"}
    )
    assert response.status_code == 202
    assert response.json()["status"] == "accepted"

import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from agentlens.core.clickhouse import ch_manager

@pytest.fixture
def auth_headers():
    return {"X-API-Key": "al_pk_default_key"}

def test_traces_list(client, auth_headers):
    mock_data = [
        {"trace_id": "t1", "name": "agent1", "duration_ms": 100.0, "status": "OK", "total_cost_usd": 0.005}
    ]
    with patch.object(ch_manager, "query_as_dicts") as mock_query:
        # Mock traces and count queries
        mock_query.side_effect = [mock_data, [{"count": 1}]]
        
        response = client.get("/api/v1/traces", headers=auth_headers)
        assert response.status_code == 200
        res_json = response.json()
        assert "traces" in res_json
        assert len(res_json["traces"]) == 1
        assert res_json["traces"][0]["trace_id"] == "t1"
        assert res_json["total"] == 1

def test_trace_detail_and_graph(client, auth_headers):
    mock_trace = [{"trace_id": "t1", "name": "agent1", "duration_ms": 100.0, "status": "OK"}]
    mock_spans = [
        {"span_id": "s1", "parent_span_id": None, "name": "root", "span_kind": "AGENT", "duration_ms": 100.0, "status": "OK"},
        {"span_id": "s2", "parent_span_id": "s1", "name": "llm", "span_kind": "LLM", "duration_ms": 80.0, "status": "OK"}
    ]
    
    with patch.object(ch_manager, "query_as_dicts") as mock_query:
        # 1. Detail
        mock_query.side_effect = [mock_trace, mock_spans]
        response = client.get("/api/v1/traces/t1", headers=auth_headers)
        assert response.status_code == 200
        res_json = response.json()
        assert res_json["trace_id"] == "t1"
        assert len(res_json["spans"]) == 2
        
        # 2. Graph
        mock_query.side_effect = [mock_spans]
        response = client.get("/api/v1/traces/t1/graph", headers=auth_headers)
        assert response.status_code == 200
        graph_json = response.json()
        assert "nodes" in graph_json
        assert "edges" in graph_json
        assert len(graph_json["nodes"]) == 2
        assert len(graph_json["edges"]) == 1
        assert graph_json["edges"][0]["source"] == "s1"
        assert graph_json["edges"][0]["target"] == "s2"

def test_analytics_overview(client, auth_headers):
    mock_overview = [
        {"total_traces": 10, "total_cost": 0.05, "total_tokens": 5000, "avg_latency": 150.0, "error_rate": 0.1}
    ]
    with patch.object(ch_manager, "query_as_dicts") as mock_query:
        mock_query.return_value = mock_overview
        response = client.get("/api/v1/analytics/overview", headers=auth_headers)
        assert response.status_code == 200
        res_json = response.json()
        assert res_json["total_traces"] == 10
        assert res_json["total_cost"] == 0.05
        assert res_json["total_tokens"] == 5000

def test_otlp_http_parsing():
    from agentlens.ingestion.otlp_parser import parse_otlp_payload
    sample_otlp = {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": "my-otel-agent"}}
                    ]
                },
                "scopeSpans": [
                    {
                        "spans": [
                            {
                                "traceId": "4bf92f3577b34da6a3ce929d0e0e4736",
                                "spanId": "00f067aa0ba902b7",
                                "name": "chat_completion",
                                "startTimeUnixNano": "1672531199000000000",
                                "endTimeUnixNano": "1672531201000000000",
                                "attributes": [
                                    {"key": "gen_ai.request.model", "value": {"stringValue": "gpt-4"}},
                                    {"key": "gen_ai.usage.input_tokens", "value": {"intValue": 100}},
                                    {"key": "gen_ai.usage.output_tokens", "value": {"intValue": 50}}
                                ],
                                "status": {"code": 1}
                            }
                        ]
                    }
                ]
            }
        ]
    }
    
    traces = parse_otlp_payload(sample_otlp, "project_123")
    assert len(traces) == 1
    trace = traces[0]
    assert trace["name"] == "my-otel-agent"
    assert trace["project_id"] == "project_123"
    assert len(trace["spans"]) == 1
    
    span = trace["spans"][0]
    assert span["name"] == "chat_completion"
    assert span["span_kind"] == "LLM"
    assert span["model"] == "gpt-4"
    assert span["prompt_tokens"] == 100
    assert span["completion_tokens"] == 50

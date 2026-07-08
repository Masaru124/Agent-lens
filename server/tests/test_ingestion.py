import pytest
from agentlens.ingestion.processor import process_payload
from agentlens.core.blob_store import blob_store

def test_process_payload_normal():
    trace = {
        "trace_id": "trace-123",
        "name": "orchestrator",
        "start_time": "2026-07-08T00:00:00.000Z",
        "end_time": "2026-07-08T00:00:02.500Z",
        "spans": [
            {
                "span_id": "span-1",
                "name": "llm_call",
                "span_kind": "LLM",
                "start_time": "2026-07-08T00:00:00.500Z",
                "end_time": "2026-07-08T00:00:02.000Z",
                "status": "OK",
                "model": "gpt-4o",
                "provider": "openai",
                "prompt_tokens": 100,
                "completion_tokens": 50,
                "input": "Short prompt",
                "output": "Short completion"
            }
        ]
    }
    
    processed_trace, processed_spans = process_payload(trace)
    
    assert processed_trace["trace_id"] == "trace-123"
    assert processed_trace["duration_ms"] == 2500.0
    assert processed_trace["span_count"] == 1
    assert processed_trace["total_tokens"] == 150
    assert processed_trace["total_cost_usd"] > 0.0
    
    assert len(processed_spans) == 1
    span = processed_spans[0]
    assert span["span_id"] == "span-1"
    assert span["duration_ms"] == 1500.0
    assert "Short prompt" in span["input_preview"]
    assert span["input_ref"] is None

def test_process_payload_large_data():
    large_input = "A" * 600
    trace = {
        "trace_id": "trace-large",
        "name": "orchestrator",
        "start_time": "2026-07-08T00:00:00.000Z",
        "end_time": "2026-07-08T00:00:02.500Z",
        "spans": [
            {
                "span_id": "span-large",
                "name": "llm_call",
                "span_kind": "LLM",
                "start_time": "2026-07-08T00:00:00.500Z",
                "end_time": "2026-07-08T00:00:02.000Z",
                "status": "OK",
                "model": "gpt-4o",
                "input": large_input,
                "output": "Short completion"
            }
        ]
    }
    
    processed_trace, processed_spans = process_payload(trace)
    
    assert len(processed_spans) == 1
    span = processed_spans[0]
    assert span["input_ref"] is not None
    assert span["input_ref"].startswith("local://trace-large/span-large_input")
    assert len(span["input_preview"]) == 500
    
    # Retrieve it back from blob store
    retrieved = blob_store.get_payload(span["input_ref"])
    assert retrieved == large_input

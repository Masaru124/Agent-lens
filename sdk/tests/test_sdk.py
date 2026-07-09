import pytest
import time
import asyncio
import uuid
from unittest.mock import MagicMock, patch
import agentlens_sdk as sdk
from agentlens_sdk import trace, span, SpanKind, current_trace
from agentlens_sdk import context

@pytest.fixture(autouse=True)
def cleanup_sdk():
    # Reset context before and after each test
    token_trace = context.set_current_trace_id(None)
    token_span = context.set_current_span_id(None)
    yield
    context._trace_id_var.reset(token_trace)
    context._span_id_var.reset(token_span)

def test_cost_calculation():
    from agentlens_sdk.pricing import calculate_cost
    # gpt-4o rate: $5/$15 per 1M prompt/completion tokens
    cost = calculate_cost("gpt-4o-2024-08-06", 1000, 2000)
    expected = (1000 * 5.0 + 2000 * 15.0) / 1_000_000.0
    assert cost == pytest.approx(expected)
    
    # Unknown model should cost 0.0
    assert calculate_cost("non-existent-model", 1000, 1000) == 0.0

@patch("requests.post")
def test_sync_nesting(mock_post):
    mock_response = MagicMock()
    mock_response.status_code = 202
    mock_post.return_value = mock_response

    # Initialize SDK
    sdk.init(api_key="test_key", host="http://localhost:8340", project="test-project")
    
    @trace(name="main_flow")
    def run_main():
        current_trace().set_user("user_999")
        current_trace().set_session("session_888")
        step_one()
        step_two()
        
    @span(name="step_one", kind=SpanKind.RETRIEVER)
    def step_one():
        pass
        
    @span(name="step_two", kind=SpanKind.LLM)
    def step_two():
        nested_call()
        
    @span(name="nested_call", kind=SpanKind.TOOL)
    def nested_call():
        pass

    run_main()
    
    # Wait for background exporter to process (flushes on stop or queue drain)
    sdk._exporter.stop()
    
    # Verify requests.post was called
    assert mock_post.called
    args, kwargs = mock_post.call_args
    body = kwargs["json"]
    assert "batch" in body
    assert len(body["batch"]) == 1
    
    trace_payload = body["batch"][0]
    assert trace_payload["name"] == "main_flow"
    assert trace_payload["user_id"] == "user_999"
    assert trace_payload["session_id"] == "session_888"
    assert len(trace_payload["spans"]) == 3
    
    # Verify span names and kinds
    span_names = [s["name"] for s in trace_payload["spans"]]
    assert "step_one" in span_names
    assert "step_two" in span_names
    assert "nested_call" in span_names
    
    # Verify parenting
    step_one_span = next(s for s in trace_payload["spans"] if s["name"] == "step_one")
    step_two_span = next(s for s in trace_payload["spans"] if s["name"] == "step_two")
    nested_span = next(s for s in trace_payload["spans"] if s["name"] == "nested_call")
    
    assert step_one_span["parent_span_id"] is None
    assert step_two_span["parent_span_id"] is None
    assert nested_span["parent_span_id"] == step_two_span["span_id"]

@pytest.mark.asyncio
@patch("requests.post")
async def test_async_nesting(mock_post):
    mock_response = MagicMock()
    mock_response.status_code = 202
    mock_post.return_value = mock_response

    # Initialize SDK
    sdk.init(api_key="test_key", host="http://localhost:8340", project="test-project")
    
    @trace(name="async_flow")
    async def run_async():
        await async_step()
        
    @span(name="async_step", kind=SpanKind.LLM)
    async def async_step():
        pass
        
    await run_async()
    
    sdk._exporter.stop()
    
    assert mock_post.called
    body = mock_post.call_args[1]["json"]
    trace_payload = body["batch"][0]
    assert trace_payload["name"] == "async_flow"
    assert len(trace_payload["spans"]) == 1
    assert trace_payload["spans"][0]["name"] == "async_step"

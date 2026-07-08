import os
import tempfile
import shutil
import json
from unittest.mock import MagicMock

# Set up temp environment
temp_dir = tempfile.mkdtemp()
os.environ["SQLITE_PATH"] = os.path.join(temp_dir, "test.db")
os.environ["REDIS_URL"] = "redis://localhost:6379/9"
os.environ["BLOB_STORAGE_PATH"] = os.path.join(temp_dir, "blobs")

from agentlens.ingestion.processor import process_payload
from agentlens.core.blob_store import blob_store
from agentlens.core.pricing import calculate_cost

def run_verification():
    print("--- Starting Pipeline Verification ---")
    
    # 1. Prepare sample batch
    sample_batch = {
        "trace_id": "test-trace-id-999",
        "name": "support_agent",
        "start_time": "2026-07-08T00:00:00.000Z",
        "end_time": "2026-07-08T00:00:04.500Z",
        "spans": [
            {
                "span_id": "span-normal",
                "name": "retriever",
                "span_kind": "RETRIEVER",
                "start_time": "2026-07-08T00:00:00.100Z",
                "end_time": "2026-07-08T00:00:00.900Z",
                "input": "normal query",
                "output": "retrieved context docs"
            },
            {
                "span_id": "span-large-payload",
                "name": "gpt-4o-completion",
                "span_kind": "LLM",
                "model": "gpt-4o",
                "start_time": "2026-07-08T00:00:01.000Z",
                "end_time": "2026-07-08T00:00:04.000Z",
                "prompt_tokens": 1200,
                "completion_tokens": 400,
                # Input > 500 chars to test blob redirection
                "input": {"messages": [{"role": "system", "content": "You are a helpful assistant." * 30}]},
                "output": {"result": "Short reply"}
            }
        ]
    }
    
    # 2. Process payload
    processed_trace, processed_spans = process_payload(sample_batch)
    
    print("\n[Trace Statistics]")
    print(f"  Trace ID: {processed_trace['trace_id']}")
    print(f"  Duration: {processed_trace['duration_ms']} ms")
    print(f"  Spans processed: {processed_trace['span_count']}")
    print(f"  Total tokens: {processed_trace['total_tokens']}")
    print(f"  Calculated cost: ${processed_trace['total_cost_usd']:.6f}")
    
    # 3. Assert trace properties
    assert processed_trace["span_count"] == 2
    assert processed_trace["total_tokens"] == 1600
    
    # Check normal span
    normal_span = next(s for s in processed_spans if s["span_id"] == "span-normal")
    assert normal_span["input_ref"] is None
    assert normal_span["input_preview"] == 'normal query'
    
    # Check large span
    large_span = next(s for s in processed_spans if s["span_id"] == "span-large-payload")
    print("\n[Large Span Blob Redirection]")
    print(f"  Input ref: {large_span['input_ref']}")
    print(f"  Input preview: {large_span['input_preview'][:80]}...")
    
    assert large_span["input_ref"] is not None
    assert len(large_span["input_preview"]) == 500
    
    # Verify file was written to disk
    blob_content_str = blob_store.get_payload(large_span["input_ref"])
    blob_content = json.loads(blob_content_str)
    assert "messages" in blob_content
    print("  Successfully verified full payload resides in local blob store!")
    
    print("\n--- Pipeline Verification Passed! ---")

if __name__ == "__main__":
    try:
        run_verification()
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

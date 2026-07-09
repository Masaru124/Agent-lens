import time
import uuid
import agentlens_sdk as sdk
from agentlens_sdk import trace, span, SpanKind, current_trace
from agentlens_sdk import context

# Initialize the SDK pointing to the running backend container
sdk.init(
    api_key="al_pk_default_key",
    host="http://localhost:8340",
    project="project_default"
)

last_trace_id = None

@trace(name="sdk_verification_trace")
def execute_agent_loop(query: str):
    global last_trace_id
    last_trace_id = context.get_current_trace_id()
    print(f"Starting agent loop for Trace ID: {last_trace_id}...")
    current_trace().set_user("user_sdk_verify")
    current_trace().set_session("session_sdk_verify")
    current_trace().set_tags(["sdk-verify", "test"])
    current_trace().set_metadata({"env": "testing"})
    
    results = retrieve_docs(query)
    reply = call_llm(query, results)
    return reply

@span(name="retrieve_docs", kind=SpanKind.RETRIEVER)
def retrieve_docs(query: str):
    time.sleep(0.05)
    return ["Doc 1: AgentLens is awesome", "Doc 2: ClickHouse is super fast"]

@span(name="call_llm", kind=SpanKind.LLM)
def call_llm(query: str, docs: list):
    time.sleep(0.1)
    return "AgentLens is an open-source agent observability platform."

if __name__ == "__main__":
    print("--- Running SDK Ingest Verification ---")
    execute_agent_loop("What is AgentLens?")
    
    # 1. Drain the exporter queue and shutdown worker thread (guarantees trace is in ClickHouse)
    sdk._exporter.stop()
    print("Trace successfully exported to AgentLens!")
    
    # Sleep to allow async ingestion to insert trace row in ClickHouse
    print("Waiting for background ingestion worker...")
    time.sleep(1.0)
    
    # 2. Submit user feedback post-execution
    print(f"Submitting feedback for Trace ID {last_trace_id}...")
    success = sdk._client.send_feedback(last_trace_id, score=1, text="Post-execution SDK feedback test")
    if success:
        print("Feedback successfully submitted!")
    else:
        print("Feedback submission failed!")

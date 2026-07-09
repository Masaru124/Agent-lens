import os
import logging
from typing import Optional, List, Dict, Any
from agentlens_sdk.decorators import trace, span
from agentlens_sdk.types import SpanKind
from agentlens_sdk.client import AgentLensClient
from agentlens_sdk.exporter import BatchExporter
from agentlens_sdk import context

_client: Optional[AgentLensClient] = None
_exporter: Optional[BatchExporter] = None
_project: str = "default"

def init(
    api_key: Optional[str] = None,
    host: Optional[str] = None,
    project: Optional[str] = None,
    auto_instrument: Optional[List[str]] = None
) -> None:
    global _client, _exporter, _project
    
    api_key = api_key or os.getenv("AGENTLENS_API_KEY")
    host = host or os.getenv("AGENTLENS_HOST", "http://localhost:8340")
    _project = project or os.getenv("AGENTLENS_PROJECT", "default")
    
    if not api_key:
        raise ValueError("AgentLens API Key is required. Pass api_key to init() or set AGENTLENS_API_KEY environment variable.")
        
    _client = AgentLensClient(api_key=api_key, host=host)
    _exporter = BatchExporter(client=_client)
    _exporter.start()
    
    if auto_instrument:
        if "openai" in auto_instrument:
            from agentlens_sdk.integrations.openai import patch_openai
            patch_openai()
        if "anthropic" in auto_instrument:
            from agentlens_sdk.integrations.anthropic import patch_anthropic
            patch_anthropic()
        if "gemini" in auto_instrument or "google" in auto_instrument:
            from agentlens_sdk.integrations.gemini import patch_gemini
            patch_gemini()

class CurrentTraceHelper:
    def set_user(self, user_id: str) -> None:
        context.set_user_id(user_id)
        
    def set_session(self, session_id: str) -> None:
        context.set_session_id(session_id)
        
    def set_tags(self, tags: List[str]) -> None:
        context.set_tags(tags)
        
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        context.set_metadata(metadata)
        
    def set_feedback(self, score: int, text: str = "") -> None:
        trace_id = context.get_current_trace_id()
        if trace_id and _client:
            _client.send_feedback(trace_id, score, text)

def current_trace() -> CurrentTraceHelper:
    return CurrentTraceHelper()

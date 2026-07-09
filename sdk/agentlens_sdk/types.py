from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

class SpanKind(str, Enum):
    AGENT = "AGENT"
    LLM = "LLM"
    TOOL = "TOOL"
    RETRIEVER = "RETRIEVER"
    CHAIN = "CHAIN"
    EMBEDDING = "EMBEDDING"
    RERANK = "RERANK"
    GUARDRAIL = "GUARDRAIL"
    CUSTOM = "CUSTOM"

class SpanStatus(str, Enum):
    OK = "OK"
    ERROR = "ERROR"
    UNSET = "UNSET"

class SpanPayload(BaseModel):
    span_id: str
    parent_span_id: Optional[str] = None
    name: str
    span_kind: SpanKind
    start_time: str
    end_time: str
    status: SpanStatus = SpanStatus.UNSET
    status_message: str = ""
    
    # LLM-specific fields
    model: Optional[str] = None
    provider: Optional[str] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    cost_usd: Optional[float] = None
    temperature: Optional[float] = None
    
    # Inputs/outputs
    input: Optional[Any] = None
    output: Optional[Any] = None
    
    # Tool-specific fields
    tool_name: Optional[str] = None
    tool_args: Optional[str] = None  # JSON string
    
    # Arbitrary metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)

class TracePayload(BaseModel):
    trace_id: str
    name: str
    start_time: str
    end_time: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    spans: List[SpanPayload] = Field(default_factory=list)

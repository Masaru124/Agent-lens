from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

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

class Status(str, Enum):
    OK = "OK"
    ERROR = "ERROR"
    UNSET = "UNSET"

class SpanIngest(BaseModel):
    span_id: str
    parent_span_id: Optional[str] = None
    name: str
    span_kind: SpanKind
    start_time: datetime
    end_time: datetime
    status: Status = Status.UNSET
    status_message: Optional[str] = ""
    
    # LLM specific
    model: Optional[str] = ""
    provider: Optional[str] = ""
    prompt_tokens: Optional[int] = 0
    completion_tokens: Optional[int] = 0
    total_tokens: Optional[int] = 0
    cost_usd: Optional[float] = 0.0
    temperature: Optional[float] = None
    
    # Inputs/outputs (could be dicts, strings, etc.)
    input: Optional[Any] = None
    output: Optional[Any] = None
    
    # Tool specific
    tool_name: Optional[str] = None
    tool_args: Optional[Any] = None
    
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)

class TraceIngest(BaseModel):
    trace_id: str
    name: str
    start_time: datetime
    end_time: datetime
    user_id: Optional[str] = ""
    session_id: Optional[str] = ""
    tags: Optional[List[str]] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    spans: List[SpanIngest]

class IngestionBatch(BaseModel):
    batch: List[TraceIngest]

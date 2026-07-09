import contextvars
from typing import Optional, List, Dict, Any

# ContextVar declarations for async-safe context propagation
_trace_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("current_trace_id", default=None)
_span_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("current_span_id", default=None)
_trace_spans_var: contextvars.ContextVar[Optional[List[Dict[str, Any]]]] = contextvars.ContextVar("current_trace_spans", default=None)
_user_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("current_user_id", default=None)
_session_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("current_session_id", default=None)
_tags_var: contextvars.ContextVar[List[str]] = contextvars.ContextVar("current_tags", default=[])
_metadata_var: contextvars.ContextVar[Dict[str, Any]] = contextvars.ContextVar("current_metadata", default={})

def get_current_trace_id() -> Optional[str]:
    return _trace_id_var.get()

def set_current_trace_id(trace_id: Optional[str]) -> contextvars.Token:
    return _trace_id_var.set(trace_id)

def reset_current_trace_id(token: contextvars.Token) -> None:
    _trace_id_var.reset(token)

def get_current_span_id() -> Optional[str]:
    return _span_id_var.get()

def set_current_span_id(span_id: Optional[str]) -> contextvars.Token:
    return _span_id_var.set(span_id)

def reset_current_span_id(token: contextvars.Token) -> None:
    _span_id_var.reset(token)

def get_user_id() -> Optional[str]:
    return _user_id_var.get()

def set_user_id(user_id: Optional[str]) -> contextvars.Token:
    return _user_id_var.set(user_id)

def get_session_id() -> Optional[str]:
    return _session_id_var.get()

def set_session_id(session_id: Optional[str]) -> contextvars.Token:
    return _session_id_var.set(session_id)

def get_tags() -> List[str]:
    return _tags_var.get()

def set_tags(tags: List[str]) -> contextvars.Token:
    return _tags_var.set(tags)

def get_metadata() -> Dict[str, Any]:
    return _metadata_var.get()

def set_metadata(metadata: Dict[str, Any]) -> contextvars.Token:
    return _metadata_var.set(metadata)

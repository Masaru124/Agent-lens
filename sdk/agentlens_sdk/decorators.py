import functools
import uuid
import time
import datetime
import inspect
from typing import Optional, Dict, Any, List
from agentlens_sdk import context
from agentlens_sdk.types import SpanKind, SpanStatus

def trace(name: Optional[str] = None):
    def decorator(func):
        trace_name = name or func.__name__
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # If already inside a trace scope, represent this as a CUSTOM span
            if context.get_current_trace_id() is not None:
                return span(name=trace_name, kind=SpanKind.CUSTOM)(func)(*args, **kwargs)
                
            trace_id = str(uuid.uuid4())
            token_trace = context.set_current_trace_id(trace_id)
            
            spans_list: List[Dict[str, Any]] = []
            token_spans = context._trace_spans_var.set(spans_list)
            
            # Initialize metadata scopes
            token_user = context._user_id_var.set(None)
            token_sess = context._session_id_var.set(None)
            token_tags = context._tags_var.set([])
            token_meta = context._metadata_var.set({})
            
            start_time = datetime.datetime.utcnow().isoformat() + "Z"
            start_perf = time.perf_counter()
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                # Fetch dynamically populated values from execution context
                user_id = context.get_user_id()
                session_id = context.get_session_id()
                tags = context.get_tags()
                meta = context.get_metadata()
                
                trace_payload = {
                    "trace_id": trace_id,
                    "name": trace_name,
                    "start_time": start_time,
                    "end_time": end_time,
                    "user_id": user_id,
                    "session_id": session_id,
                    "tags": tags,
                    "metadata": meta,
                    "spans": spans_list
                }
                
                # Clean up context
                context.reset_current_trace_id(token_trace)
                context._trace_spans_var.reset(token_spans)
                context._user_id_var.reset(token_user)
                context._session_id_var.reset(token_sess)
                context._tags_var.reset(token_tags)
                context._metadata_var.reset(token_meta)
                
                # Push payload to background exporter
                from agentlens_sdk import _exporter
                if _exporter:
                    _exporter.enqueue_trace(trace_payload)

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            if context.get_current_trace_id() is not None:
                return await span(name=trace_name, kind=SpanKind.CUSTOM)(func)(*args, **kwargs)
                
            trace_id = str(uuid.uuid4())
            token_trace = context.set_current_trace_id(trace_id)
            
            spans_list = []
            token_spans = context._trace_spans_var.set(spans_list)
            
            token_user = context._user_id_var.set(None)
            token_sess = context._session_id_var.set(None)
            token_tags = context._tags_var.set([])
            token_meta = context._metadata_var.set({})
            
            start_time = datetime.datetime.utcnow().isoformat() + "Z"
            
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                user_id = context.get_user_id()
                session_id = context.get_session_id()
                tags = context.get_tags()
                meta = context.get_metadata()
                
                trace_payload = {
                    "trace_id": trace_id,
                    "name": trace_name,
                    "start_time": start_time,
                    "end_time": end_time,
                    "user_id": user_id,
                    "session_id": session_id,
                    "tags": tags,
                    "metadata": meta,
                    "spans": spans_list
                }
                
                context.reset_current_trace_id(token_trace)
                context._trace_spans_var.reset(token_spans)
                context._user_id_var.reset(token_user)
                context._session_id_var.reset(token_sess)
                context._tags_var.reset(token_tags)
                context._metadata_var.reset(token_meta)
                
                from agentlens_sdk import _exporter
                if _exporter:
                    _exporter.enqueue_trace(trace_payload)

        if inspect.iscoroutinefunction(func):
            return async_wrapper
        return wrapper
    return decorator

def span(name: Optional[str] = None, kind: SpanKind = SpanKind.CUSTOM):
    def decorator(func):
        span_name = name or func.__name__
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            trace_id = context.get_current_trace_id()
            # If not in a trace scope, run normally
            if not trace_id:
                return func(*args, **kwargs)
                
            span_id = str(uuid.uuid4())
            parent_span_id = context.get_current_span_id()
            
            token_span = context.set_current_span_id(span_id)
            start_time = datetime.datetime.utcnow().isoformat() + "Z"
            
            input_val = None
            if args or kwargs:
                input_val = {"args": [str(a) for a in args], "kwargs": {k: str(v) for k, v in kwargs.items()}}
                
            status = SpanStatus.OK
            status_message = ""
            
            try:
                result = func(*args, **kwargs)
                output_val = str(result) if result is not None else None
                return result
            except Exception as e:
                status = SpanStatus.ERROR
                status_message = str(e)
                raise
            finally:
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": span_name,
                    "span_kind": kind.value if isinstance(kind, SpanKind) else kind,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": status.value,
                    "status_message": status_message,
                    "input": input_val,
                    "output": output_val
                }
                
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                    
                context.reset_current_span_id(token_span)

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            trace_id = context.get_current_trace_id()
            if not trace_id:
                return await func(*args, **kwargs)
                
            span_id = str(uuid.uuid4())
            parent_span_id = context.get_current_span_id()
            
            token_span = context.set_current_span_id(span_id)
            start_time = datetime.datetime.utcnow().isoformat() + "Z"
            
            input_val = None
            if args or kwargs:
                input_val = {"args": [str(a) for a in args], "kwargs": {k: str(v) for k, v in kwargs.items()}}
                
            status = SpanStatus.OK
            status_message = ""
            
            try:
                result = await func(*args, **kwargs)
                output_val = str(result) if result is not None else None
                return result
            except Exception as e:
                status = SpanStatus.ERROR
                status_message = str(e)
                raise
            finally:
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": span_name,
                    "span_kind": kind.value if isinstance(kind, SpanKind) else kind,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": status.value,
                    "status_message": status_message,
                    "input": input_val,
                    "output": output_val
                }
                
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                    
                context.reset_current_span_id(token_span)

        if inspect.iscoroutinefunction(func):
            return async_wrapper
        return wrapper
    return decorator

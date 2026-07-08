import json
from datetime import datetime
from typing import Dict, Any, List, Tuple
from agentlens.core.blob_store import blob_store
from agentlens.core.pricing import calculate_cost

def parse_datetime(dt_val: Any) -> datetime:
    if isinstance(dt_val, datetime):
        return dt_val
    if isinstance(dt_val, str):
        # Handle trailing Z
        if dt_val.endswith("Z"):
            dt_val = dt_val[:-1] + "+00:00"
        return datetime.fromisoformat(dt_val)
    raise ValueError(f"Unsupported datetime type: {type(dt_val)}")

def process_payload(trace: dict) -> Tuple[dict, List[dict]]:
    """
    Processes a trace and its spans.
    Returns a tuple of (processed_trace, list_of_processed_spans).
    """
    trace_id = trace["trace_id"]
    project_id = trace.get("project_id", "default")
    
    start_time = parse_datetime(trace["start_time"])
    end_time = parse_datetime(trace["end_time"])
    duration_ms = (end_time - start_time).total_seconds() * 1000.0
    
    processed_spans = []
    
    total_tokens = 0
    prompt_tokens = 0
    completion_tokens = 0
    total_cost_usd = 0.0
    
    for span in trace.get("spans", []):
        span_id = span["span_id"]
        
        span_start = parse_datetime(span["start_time"])
        span_end = parse_datetime(span["end_time"])
        span_duration_ms = (span_end - span_start).total_seconds() * 1000.0
        
        span_prompt_tokens = span.get("prompt_tokens") or 0
        span_completion_tokens = span.get("completion_tokens") or 0
        span_total_tokens = span.get("total_tokens") or (span_prompt_tokens + span_completion_tokens)
        
        span_cost = span.get("cost_usd") or 0.0
        if span_cost == 0.0 and span.get("span_kind") == "LLM":
            span_cost = calculate_cost(
                span.get("model") or "",
                span_prompt_tokens,
                span_completion_tokens
            )
            
        total_tokens += span_total_tokens
        prompt_tokens += span_prompt_tokens
        completion_tokens += span_completion_tokens
        total_cost_usd += span_cost
        
        # Process Input
        input_data = span.get("input")
        input_str = json.dumps(input_data) if isinstance(input_data, (dict, list)) else str(input_data or "")
        if len(input_str) > 500:
            input_ref = blob_store.put_payload(trace_id, span_id, "input", input_data)
            input_preview = input_str[:500]
        else:
            input_ref = None
            input_preview = input_str
            
        # Process Output
        output_data = span.get("output")
        output_str = json.dumps(output_data) if isinstance(output_data, (dict, list)) else str(output_data or "")
        if len(output_str) > 500:
            output_ref = blob_store.put_payload(trace_id, span_id, "output", output_data)
            output_preview = output_str[:500]
        else:
            output_ref = None
            output_preview = output_str
            
        tool_args = span.get("tool_args")
        tool_args_str = json.dumps(tool_args) if isinstance(tool_args, (dict, list)) else (str(tool_args) if tool_args else None)

        processed_span = {
            "span_id": span_id,
            "trace_id": trace_id,
            "parent_span_id": span.get("parent_span_id"),
            "project_id": project_id,
            "start_time": span_start,
            "end_time": span_end,
            "duration_ms": span_duration_ms,
            "name": span["name"],
            "span_kind": span["span_kind"],
            "status": span.get("status", "UNSET"),
            "status_message": span.get("status_message", ""),
            "model": span.get("model", ""),
            "provider": span.get("provider", ""),
            "prompt_tokens": span_prompt_tokens,
            "completion_tokens": span_completion_tokens,
            "total_tokens": span_total_tokens,
            "cost_usd": span_cost,
            "temperature": span.get("temperature"),
            "input_preview": input_preview,
            "output_preview": output_preview,
            "input_ref": input_ref,
            "output_ref": output_ref,
            "tool_name": span.get("tool_name"),
            "tool_args": tool_args_str,
            "metadata": json.dumps(span.get("metadata", {})),
            "eval_scores": json.dumps(span.get("eval_scores", {})),
            "schema_version": 1
        }
        processed_spans.append(processed_span)
        
    processed_trace = {
        "trace_id": trace_id,
        "project_id": project_id,
        "start_time": start_time,
        "end_time": end_time,
        "duration_ms": duration_ms,
        "name": trace["name"],
        "status": trace.get("status", "UNSET"),
        "status_message": trace.get("status_message", ""),
        "user_id": trace.get("user_id", ""),
        "session_id": trace.get("session_id", ""),
        "metadata": json.dumps(trace.get("metadata", {})),
        "tags": trace.get("tags") or [],
        "total_tokens": total_tokens,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_cost_usd": total_cost_usd,
        "span_count": len(processed_spans),
        "user_feedback_score": trace.get("user_feedback_score"),
        "user_feedback_text": trace.get("user_feedback_text"),
        "schema_version": 1
    }
    
    return processed_trace, processed_spans

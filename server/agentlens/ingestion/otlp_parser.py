import uuid
import datetime
from typing import Dict, Any, List
from agentlens.core.models import SpanKind, Status

def format_hex_as_uuid(hex_str: str) -> str:
    """Converts a raw hex string to a standard UUID string if possible, else returns original."""
    if not hex_str:
        return ""
    if len(hex_str) == 32:
        return f"{hex_str[:8]}-{hex_str[8:12]}-{hex_str[12:16]}-{hex_str[16:20]}-{hex_str[20:]}"
    elif len(hex_str) == 16:
        # Standard OTel span ID is 8 bytes (16 hex chars). We can just use it directly.
        return hex_str
    return hex_str

def parse_otel_value(val_wrapper: Dict[str, Any]) -> Any:
    if "stringValue" in val_wrapper:
        return val_wrapper["stringValue"]
    elif "intValue" in val_wrapper:
        return int(val_wrapper["intValue"])
    elif "doubleValue" in val_wrapper:
        return float(val_wrapper["doubleValue"])
    elif "boolValue" in val_wrapper:
        return bool(val_wrapper["boolValue"])
    elif "arrayValue" in val_wrapper:
        values = val_wrapper["arrayValue"].get("values", [])
        return [parse_otel_value(v) for v in values]
    elif "kvlistValue" in val_wrapper:
        values = val_wrapper["kvlistValue"].get("values", [])
        return {item["key"]: parse_otel_value(item["value"]) for item in values}
    return None

def parse_otel_time(time_unix_nano: str) -> str:
    try:
        nano = int(time_unix_nano)
        dt = datetime.datetime.utcfromtimestamp(nano / 1e9)
        return dt.isoformat() + "Z"
    except Exception:
        # Fallback to current time
        return datetime.datetime.utcnow().isoformat() + "Z"

def parse_otlp_payload(payload: Dict[str, Any], project_id: str = "default") -> List[Dict[str, Any]]:
    """
    Parses an OTLP resourceSpans payload into a list of TracePayload dictionaries.
    """
    traces_map: Dict[str, Dict[str, Any]] = {}
    
    resource_spans = payload.get("resourceSpans", [])
    for rs in resource_spans:
        # Resource level attributes (e.g. service name, environment)
        resource_attrs = {}
        for attr in rs.get("resource", {}).get("attributes", []):
            key = attr["key"]
            resource_attrs[key] = parse_otel_value(attr["value"])
            
        scope_spans = rs.get("scopeSpans", [])
        for ss in scope_spans:
            spans = ss.get("spans", [])
            for s in spans:
                trace_id_raw = s.get("traceId", "")
                trace_id = format_hex_as_uuid(trace_id_raw)
                if not trace_id:
                    continue
                    
                span_id = format_hex_as_uuid(s.get("spanId", ""))
                parent_span_id_raw = s.get("parentSpanId", "")
                parent_span_id = format_hex_as_uuid(parent_span_id_raw) if parent_span_id_raw else None
                
                # Parse attributes
                attrs = {}
                for attr in s.get("attributes", []):
                    attrs[attr["key"]] = parse_otel_value(attr["value"])
                    
                # Map timing
                start_time = parse_otel_time(s.get("startTimeUnixNano", "0"))
                end_time = parse_otel_time(s.get("endTimeUnixNano", "0"))
                
                # Map Span Kind based on GenAI attributes
                # If model is set, it's an LLM span
                span_kind = SpanKind.CUSTOM
                if "gen_ai.request.model" in attrs:
                    span_kind = SpanKind.LLM
                elif "tool" in s.get("name", "").lower() or "tool_name" in attrs:
                    span_kind = SpanKind.TOOL
                elif "retrieval" in s.get("name", "").lower() or "db" in s.get("name", "").lower():
                    span_kind = SpanKind.RETRIEVER
                elif parent_span_id is None:
                    span_kind = SpanKind.AGENT
                    
                # Map Status
                otel_status = s.get("status", {})
                status_code = otel_status.get("code", 0) # 0 = UNSET, 1 = OK, 2 = ERROR
                status = Status.UNSET
                if status_code == 1:
                    status = Status.OK
                elif status_code == 2:
                    status = Status.ERROR
                status_message = otel_status.get("message", "")
                
                # Build span payload
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": attrs.get("gen_ai.operation.name", s.get("name", "span")),
                    "span_kind": span_kind.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": status.value,
                    "status_message": status_message,
                    "project_id": project_id,
                    
                    # LLM specific attributes
                    "model": attrs.get("gen_ai.request.model"),
                    "provider": attrs.get("gen_ai.provider.name"),
                    "prompt_tokens": attrs.get("gen_ai.usage.input_tokens"),
                    "completion_tokens": attrs.get("gen_ai.usage.output_tokens"),
                    
                    # Inputs/outputs
                    "input": attrs.get("gen_ai.input.messages"),
                    "output": attrs.get("gen_ai.output.messages"),
                    
                    # Additional metadata
                    "metadata": {
                        "finish_reasons": attrs.get("gen_ai.response.finish_reasons"),
                        "resource_attributes": resource_attrs,
                        "otel_attributes": attrs
                    }
                }
                
                # Ensure trace entry in map
                if trace_id not in traces_map:
                    traces_map[trace_id] = {
                        "trace_id": trace_id,
                        "name": resource_attrs.get("service.name", s.get("name", "OTEL-Trace")),
                        "start_time": start_time,
                        "end_time": end_time,
                        "project_id": project_id,
                        "metadata": {
                            "resource_attributes": resource_attrs
                        },
                        "spans": []
                    }
                else:
                    # Update trace start/end boundaries
                    traces_map[trace_id]["start_time"] = min(traces_map[trace_id]["start_time"], start_time)
                    traces_map[trace_id]["end_time"] = max(traces_map[trace_id]["end_time"], end_time)
                    
                traces_map[trace_id]["spans"].append(span_payload)
                
    return list(traces_map.values())

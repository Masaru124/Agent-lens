import logging
from agentlens.core.clickhouse import ch_manager

logger = logging.getLogger("agentlens.ingestion.batcher")

def batch_insert_traces_and_spans(traces: list, spans: list):
    """
    Inserts a list of processed traces and spans into ClickHouse.
    """
    if not traces and not spans:
        return
        
    try:
        if traces:
            trace_columns = [
                "trace_id", "project_id", "start_time", "end_time", "duration_ms",
                "name", "status", "status_message", "user_id", "session_id",
                "metadata", "tags", "total_tokens", "prompt_tokens", "completion_tokens",
                "total_cost_usd", "span_count", "user_feedback_score", "user_feedback_text",
                "schema_version"
            ]
            trace_data = []
            for t in traces:
                trace_data.append([
                    t["trace_id"], t["project_id"], t["start_time"], t["end_time"], t["duration_ms"],
                    t["name"], t["status"], t["status_message"], t["user_id"], t["session_id"],
                    t["metadata"], t["tags"], t["total_tokens"], t["prompt_tokens"], t["completion_tokens"],
                    t["total_cost_usd"], t["span_count"], t["user_feedback_score"], t["user_feedback_text"],
                    t["schema_version"]
                ])
            ch_manager.insert("traces", trace_data, column_names=trace_columns)
            logger.info(f"Successfully batch-inserted {len(traces)} traces to ClickHouse.")
            
        if spans:
            span_columns = [
                "span_id", "trace_id", "parent_span_id", "project_id", "start_time",
                "end_time", "duration_ms", "name", "span_kind", "status",
                "status_message", "model", "provider", "prompt_tokens", "completion_tokens",
                "total_tokens", "cost_usd", "temperature", "input_preview", "output_preview",
                "input_ref", "output_ref", "tool_name", "tool_args", "metadata",
                "eval_scores", "schema_version"
            ]
            span_data = []
            for s in spans:
                span_data.append([
                    s["span_id"], s["trace_id"], s["parent_span_id"], s["project_id"], s["start_time"],
                    s["end_time"], s["duration_ms"], s["name"], s["span_kind"], s["status"],
                    s["status_message"], s["model"], s["provider"], s["prompt_tokens"], s["completion_tokens"],
                    s["total_tokens"], s["cost_usd"], s["temperature"], s["input_preview"], s["output_preview"],
                    s["input_ref"], s["output_ref"], s["tool_name"], s["tool_args"], s["metadata"],
                    s["eval_scores"], s["schema_version"]
                ])
            ch_manager.insert("spans", span_data, column_names=span_columns)
            logger.info(f"Successfully batch-inserted {len(spans)} spans to ClickHouse.")
            
    except Exception as e:
        logger.error(f"Failed to batch insert data to ClickHouse: {e}")
        raise e

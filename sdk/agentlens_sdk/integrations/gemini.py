import wrapt
import uuid
import datetime
import time
import logging
from typing import Optional, Dict, Any
from agentlens_sdk import context
from agentlens_sdk.types import SpanKind, SpanStatus

logger = logging.getLogger("agentlens.sdk.integrations.gemini")

# Standard pricing for Google GenAI models (cost per 1,000,000 tokens in USD)
GEMINI_PRICING = {
    "gemini-1.5-flash": {"prompt": 0.075, "completion": 0.30},
    "gemini-1.5-pro": {"prompt": 1.25, "completion": 5.00},
}

def calculate_gemini_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    normalized = model.lower()
    for key, rates in GEMINI_PRICING.items():
        if key in normalized:
            prompt_cost = (prompt_tokens * rates["prompt"]) / 1_000_000.0
            completion_cost = (completion_tokens * rates["completion"]) / 1_000_000.0
            return prompt_cost + completion_cost
    return 0.0

def patch_gemini() -> None:
    try:
        import google.generativeai as genai
    except ImportError:
        logger.debug("google-generativeai is not installed; skipping auto-instrumentation.")
        return
        
    try:
        # Wrap Synchronous Content Generation
        @wrapt.patch_function_wrapper('google.generativeai', 'GenerativeModel.generate_content')
        def wrap_generate(wrapped, instance, args, kwargs):
            trace_id = context.get_current_trace_id()
            if not trace_id:
                return wrapped(*args, **kwargs)
                
            span_id = str(uuid.uuid4())
            parent_span_id = context.get_current_span_id()
            token_span = context.set_current_span_id(span_id)
            
            start_time = datetime.datetime.utcnow().isoformat() + "Z"
            
            model = getattr(instance, "model_name", "gemini-model")
            contents = kwargs.get("contents") or (args[0] if args else "unknown prompt")
            
            try:
                response = wrapped(*args, **kwargs)
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                usage = getattr(response, "usage_metadata", None)
                prompt_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
                completion_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0
                cost = calculate_gemini_cost(model, prompt_tokens, completion_tokens)
                
                output_text = ""
                try:
                    output_text = getattr(response, "text", "")
                except Exception:
                    # Handle multiple candidates or streaming responses
                    output_text = str(response)
                    
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": f"gemini.generate_content:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.OK.value,
                    "status_message": "",
                    "model": model,
                    "provider": "google",
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "cost_usd": cost,
                    "input": {"contents": str(contents)},
                    "output": {"text": output_text}
                }
                
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                    
                return response
            except Exception as e:
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": f"gemini.generate_content:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.ERROR.value,
                    "status_message": str(e),
                    "model": model,
                    "provider": "google",
                    "input": {"contents": str(contents)}
                }
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                raise
            finally:
                context.reset_current_span_id(token_span)

        # Wrap Asynchronous Content Generation
        @wrapt.patch_function_wrapper('google.generativeai', 'GenerativeModel.generate_content_async')
        async def wrap_generate_async(wrapped, instance, args, kwargs):
            trace_id = context.get_current_trace_id()
            if not trace_id:
                return await wrapped(*args, **kwargs)
                
            span_id = str(uuid.uuid4())
            parent_span_id = context.get_current_span_id()
            token_span = context.set_current_span_id(span_id)
            
            start_time = datetime.datetime.utcnow().isoformat() + "Z"
            
            model = getattr(instance, "model_name", "gemini-model")
            contents = kwargs.get("contents") or (args[0] if args else "unknown prompt")
            
            try:
                response = await wrapped(*args, **kwargs)
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                usage = getattr(response, "usage_metadata", None)
                prompt_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
                completion_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0
                cost = calculate_gemini_cost(model, prompt_tokens, completion_tokens)
                
                output_text = ""
                try:
                    output_text = getattr(response, "text", "")
                except Exception:
                    output_text = str(response)
                    
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": f"gemini.generate_content:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.OK.value,
                    "status_message": "",
                    "model": model,
                    "provider": "google",
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "cost_usd": cost,
                    "input": {"contents": str(contents)},
                    "output": {"text": output_text}
                }
                
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                    
                return response
            except Exception as e:
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": f"gemini.generate_content:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.ERROR.value,
                    "status_message": str(e),
                    "model": model,
                    "provider": "google",
                    "input": {"contents": str(contents)}
                }
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                raise
            finally:
                context.reset_current_span_id(token_span)

        logger.info("Successfully auto-instrumented google-generativeai.")
    except Exception as e:
        logger.error(f"Failed to auto-patch google-generativeai: {e}")

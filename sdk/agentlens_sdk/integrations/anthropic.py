import wrapt
import uuid
import datetime
import time
import logging
from typing import Optional, Dict, Any
from agentlens_sdk import context
from agentlens_sdk.types import SpanKind, SpanStatus
from agentlens_sdk.pricing import calculate_cost

logger = logging.getLogger("agentlens.sdk.integrations.anthropic")

def patch_anthropic() -> None:
    try:
        import anthropic
    except ImportError:
        logger.debug("anthropic is not installed; skipping auto-instrumentation.")
        return
        
    try:
        # Wrap Synchronous Messages
        @wrapt.patch_function_wrapper('anthropic.resources.messages', 'Messages.create')
        def wrap_create(wrapped, instance, args, kwargs):
            trace_id = context.get_current_trace_id()
            if not trace_id:
                return wrapped(*args, **kwargs)
                
            span_id = str(uuid.uuid4())
            parent_span_id = context.get_current_span_id()
            token_span = context.set_current_span_id(span_id)
            
            start_time = datetime.datetime.utcnow().isoformat() + "Z"
            
            model = kwargs.get("model", "unknown")
            messages = kwargs.get("messages", [])
            
            try:
                response = wrapped(*args, **kwargs)
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                usage = getattr(response, "usage", None)
                prompt_tokens = getattr(usage, "input_tokens", 0) if usage else 0
                completion_tokens = getattr(usage, "output_tokens", 0) if usage else 0
                cost = calculate_cost(model, prompt_tokens, completion_tokens)
                
                content_list = getattr(response, "content", [])
                output_message = "".join([c.text for c in content_list if hasattr(c, "text")])
                
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": f"anthropic.messages:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.OK.value,
                    "status_message": "",
                    "model": model,
                    "provider": "anthropic",
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "cost_usd": cost,
                    "input": {"messages": messages},
                    "output": {"content": [{"type": "text", "text": output_message}]}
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
                    "name": f"anthropic.messages:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.ERROR.value,
                    "status_message": str(e),
                    "model": model,
                    "provider": "anthropic",
                    "input": {"messages": messages}
                }
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                raise
            finally:
                context.reset_current_span_id(token_span)

        # Wrap Asynchronous Messages
        @wrapt.patch_function_wrapper('anthropic.resources.messages', 'AsyncMessages.create')
        async def wrap_acreate(wrapped, instance, args, kwargs):
            trace_id = context.get_current_trace_id()
            if not trace_id:
                return await wrapped(*args, **kwargs)
                
            span_id = str(uuid.uuid4())
            parent_span_id = context.get_current_span_id()
            token_span = context.set_current_span_id(span_id)
            
            start_time = datetime.datetime.utcnow().isoformat() + "Z"
            
            model = kwargs.get("model", "unknown")
            messages = kwargs.get("messages", [])
            
            try:
                response = await wrapped(*args, **kwargs)
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                usage = getattr(response, "usage", None)
                prompt_tokens = getattr(usage, "input_tokens", 0) if usage else 0
                completion_tokens = getattr(usage, "output_tokens", 0) if usage else 0
                cost = calculate_cost(model, prompt_tokens, completion_tokens)
                
                content_list = getattr(response, "content", [])
                output_message = "".join([c.text for c in content_list if hasattr(c, "text")])
                
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": f"anthropic.messages:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.OK.value,
                    "status_message": "",
                    "model": model,
                    "provider": "anthropic",
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "cost_usd": cost,
                    "input": {"messages": messages},
                    "output": {"content": [{"type": "text", "text": output_message}]}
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
                    "name": f"anthropic.messages:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.ERROR.value,
                    "status_message": str(e),
                    "model": model,
                    "provider": "anthropic",
                    "input": {"messages": messages}
                }
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                raise
            finally:
                context.reset_current_span_id(token_span)

        logger.info("Successfully auto-instrumented anthropic messages.")
    except Exception as e:
        logger.error(f"Failed to auto-patch anthropic: {e}")

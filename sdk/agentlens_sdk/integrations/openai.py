import wrapt
import uuid
import datetime
import time
import logging
from typing import Optional, Dict, Any
from agentlens_sdk import context
from agentlens_sdk.types import SpanKind, SpanStatus
from agentlens_sdk.pricing import calculate_cost

logger = logging.getLogger("agentlens.sdk.integrations.openai")

def patch_openai() -> None:
    try:
        import openai
    except ImportError:
        logger.debug("openai is not installed; skipping auto-instrumentation.")
        return
        
    try:
        # Wrap Synchronous Completions
        @wrapt.patch_function_wrapper('openai.resources.chat.completions', 'Completions.create')
        def wrap_create(wrapped, instance, args, kwargs):
            trace_id = context.get_current_trace_id()
            if not trace_id:
                return wrapped(*args, **kwargs)
                
            span_id = str(uuid.uuid4())
            parent_span_id = context.get_current_span_id()
            token_span = context.set_current_span_id(span_id)
            
            start_time = datetime.datetime.utcnow().isoformat() + "Z"
            start_perf = time.perf_counter()
            
            model = kwargs.get("model", "unknown")
            messages = kwargs.get("messages", [])
            temperature = kwargs.get("temperature", None)
            
            try:
                response = wrapped(*args, **kwargs)
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                usage = getattr(response, "usage", None)
                prompt_tokens = getattr(usage, "prompt_tokens", 0) if usage else 0
                completion_tokens = getattr(usage, "completion_tokens", 0) if usage else 0
                cost = calculate_cost(model, prompt_tokens, completion_tokens)
                
                choices = getattr(response, "choices", [])
                output_message = choices[0].message.content if choices else ""
                
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": f"openai.chat.completions:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.OK.value,
                    "status_message": "",
                    "model": model,
                    "provider": "openai",
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "cost_usd": cost,
                    "temperature": temperature,
                    "input": {"messages": messages},
                    "output": {"choices": [{"message": {"role": "assistant", "content": output_message}}]}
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
                    "name": f"openai.chat.completions:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.ERROR.value,
                    "status_message": str(e),
                    "model": model,
                    "provider": "openai",
                    "input": {"messages": messages}
                }
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                raise
            finally:
                context.reset_current_span_id(token_span)

        # Wrap Asynchronous Completions
        @wrapt.patch_function_wrapper('openai.resources.chat.completions', 'AsyncCompletions.create')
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
            temperature = kwargs.get("temperature", None)
            
            try:
                response = await wrapped(*args, **kwargs)
                end_time = datetime.datetime.utcnow().isoformat() + "Z"
                
                usage = getattr(response, "usage", None)
                prompt_tokens = getattr(usage, "prompt_tokens", 0) if usage else 0
                completion_tokens = getattr(usage, "completion_tokens", 0) if usage else 0
                cost = calculate_cost(model, prompt_tokens, completion_tokens)
                
                choices = getattr(response, "choices", [])
                output_message = choices[0].message.content if choices else ""
                
                span_payload = {
                    "span_id": span_id,
                    "parent_span_id": parent_span_id,
                    "name": f"openai.chat.completions:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.OK.value,
                    "status_message": "",
                    "model": model,
                    "provider": "openai",
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "cost_usd": cost,
                    "temperature": temperature,
                    "input": {"messages": messages},
                    "output": {"choices": [{"message": {"role": "assistant", "content": output_message}}]}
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
                    "name": f"openai.chat.completions:{model}",
                    "span_kind": SpanKind.LLM.value,
                    "start_time": start_time,
                    "end_time": end_time,
                    "status": SpanStatus.ERROR.value,
                    "status_message": str(e),
                    "model": model,
                    "provider": "openai",
                    "input": {"messages": messages}
                }
                spans_list = context._trace_spans_var.get()
                if spans_list is not None:
                    spans_list.append(span_payload)
                raise
            finally:
                context.reset_current_span_id(token_span)

        logger.info("Successfully auto-instrumented openai completions.")
    except Exception as e:
        logger.error(f"Failed to auto-patch openai: {e}")

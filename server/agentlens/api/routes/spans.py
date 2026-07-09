import json
import logging
from fastapi import APIRouter, Request, HTTPException
from agentlens.core.clickhouse import ch_manager

router = APIRouter(prefix="/v1")
logger = logging.getLogger("agentlens.api.spans")

@router.get("/spans/{span_id}")
async def get_span(span_id: str, request: Request):
    project_id = getattr(request.state, "project_id", "default")
    
    query = "SELECT * FROM spans WHERE span_id = %(span_id)s AND project_id = %(project_id)s LIMIT 1"
    
    try:
        spans = ch_manager.query_as_dicts(query, {"span_id": span_id, "project_id": project_id})
        if not spans:
            raise HTTPException(status_code=404, detail="Span not found")
            
        span_data = spans[0]
        
        # Load full payload if it resides in local blob store
        from agentlens.core.blob_store import blob_store
        span_data["input_full"] = None
        span_data["output_full"] = None
        
        if span_data.get("input_ref"):
            try:
                span_data["input_full"] = json.loads(blob_store.get_payload(span_data["input_ref"]))
            except Exception:
                span_data["input_full"] = blob_store.get_payload(span_data["input_ref"])
                
        if span_data.get("output_ref"):
            try:
                span_data["output_full"] = json.loads(blob_store.get_payload(span_data["output_ref"]))
            except Exception:
                span_data["output_full"] = blob_store.get_payload(span_data["output_ref"])
                
        return span_data
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to query span detail: {e}")
        raise HTTPException(status_code=500, detail=str(e))

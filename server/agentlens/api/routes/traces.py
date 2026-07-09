import json
import logging
import redis
from typing import Optional, List
from fastapi import APIRouter, Request, HTTPException, status
from agentlens.core.models import IngestionBatch
from agentlens.config import settings
from agentlens.core.clickhouse import ch_manager

router = APIRouter(prefix="/v1")
logger = logging.getLogger("agentlens.api.traces")

# Connect to Redis
redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

@router.post("/traces", status_code=status.HTTP_202_ACCEPTED)
async def ingest_traces(payload: IngestionBatch, request: Request):
    """
    Ingest a batch of traces + spans.
    Enqueues the batch into Redis for async background worker processing.
    """
    project_id = getattr(request.state, "project_id", "default")
    
    batch_dict = payload.model_dump(mode="json")
    for trace in batch_dict["batch"]:
        trace["project_id"] = project_id
        for span in trace["spans"]:
            span["project_id"] = project_id
            
    try:
        redis_client.rpush("agentlens:ingestion_queue", json.dumps(batch_dict))
        return {"status": "accepted", "message": "Batch queued for processing"}
    except Exception as e:
        logger.error(f"Failed to enqueue batch to Redis: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to enqueue trace data to queue: {str(e)}"
        )

@router.get("/traces")
async def get_traces(
    request: Request,
    limit: int = 20,
    offset: int = 0,
    status: Optional[str] = None,
    model: Optional[str] = None,
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
    tags: Optional[str] = None,
    duration_min: Optional[float] = None,
    duration_max: Optional[float] = None,
    cost_min: Optional[float] = None,
    cost_max: Optional[float] = None,
    name: Optional[str] = None
):
    project_id = getattr(request.state, "project_id", "default")
    
    query = "SELECT * FROM traces WHERE project_id = %(project_id)s"
    params = {"project_id": project_id, "limit": limit, "offset": offset}
    
    if status is not None:
        query += " AND status = %(status)s"
        params["status"] = status
    if model is not None:
        query += " AND trace_id IN (SELECT DISTINCT trace_id FROM spans WHERE model = %(model)s AND project_id = %(project_id)s)"
        params["model"] = model
    if user_id is not None:
        query += " AND user_id = %(user_id)s"
        params["user_id"] = user_id
    if session_id is not None:
        query += " AND session_id = %(session_id)s"
        params["session_id"] = session_id
    if name is not None:
        query += " AND name = %(name)s"
        params["name"] = name
    if duration_min is not None:
        query += " AND duration_ms >= %(duration_min)s"
        params["duration_min"] = duration_min
    if duration_max is not None:
        query += " AND duration_ms <= %(duration_max)s"
        params["duration_max"] = duration_max
    if cost_min is not None:
        query += " AND total_cost_usd >= %(cost_min)s"
        params["cost_min"] = cost_min
    if cost_max is not None:
        query += " AND total_cost_usd <= %(cost_max)s"
        params["cost_max"] = cost_max
    if tags is not None:
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]
        if tag_list:
            query += " AND hasAny(tags, %(tag_list)s)"
            params["tag_list"] = tag_list
            
    query += " ORDER BY start_time DESC LIMIT %(limit)s OFFSET %(offset)s"
    
    try:
        traces = ch_manager.query_as_dicts(query, params)
        
        # Count total matches
        count_query = query.split(" ORDER BY ")[0].replace("SELECT *", "SELECT count() as count")
        count_res = ch_manager.query_as_dicts(count_query, params)
        total_count = count_res[0]["count"] if count_res else 0
        
        return {"traces": traces, "total": total_count, "limit": limit, "offset": offset}
    except Exception as e:
        logger.error(f"Failed to query traces: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/traces/{trace_id}")
async def get_trace_detail(trace_id: str, request: Request):
    project_id = getattr(request.state, "project_id", "default")
    
    trace_query = "SELECT * FROM traces WHERE trace_id = %(trace_id)s AND project_id = %(project_id)s LIMIT 1"
    spans_query = "SELECT * FROM spans WHERE trace_id = %(trace_id)s AND project_id = %(project_id)s ORDER BY start_time ASC"
    
    try:
        traces = ch_manager.query_as_dicts(trace_query, {"trace_id": trace_id, "project_id": project_id})
        if not traces:
            raise HTTPException(status_code=404, detail="Trace not found")
            
        spans = ch_manager.query_as_dicts(spans_query, {"trace_id": trace_id, "project_id": project_id})
        
        # Load full payload content from local blob store if refs exist
        from agentlens.core.blob_store import blob_store
        for s in spans:
            s["input_full"] = None
            s["output_full"] = None
            if s.get("input_ref"):
                try:
                    s["input_full"] = json.loads(blob_store.get_payload(s["input_ref"]))
                except Exception:
                    s["input_full"] = blob_store.get_payload(s["input_ref"])
            if s.get("output_ref"):
                try:
                    s["output_full"] = json.loads(blob_store.get_payload(s["output_ref"]))
                except Exception:
                    s["output_full"] = blob_store.get_payload(s["output_ref"])
                    
        trace_data = traces[0]
        trace_data["spans"] = spans
        return trace_data
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to query trace detail: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/traces/{trace_id}/graph")
async def get_trace_graph(trace_id: str, request: Request):
    project_id = getattr(request.state, "project_id", "default")
    spans_query = "SELECT span_id, parent_span_id, name, span_kind, duration_ms, status FROM spans WHERE trace_id = %(trace_id)s AND project_id = %(project_id)s"
    
    try:
        spans = ch_manager.query_as_dicts(spans_query, {"trace_id": trace_id, "project_id": project_id})
        
        nodes = []
        edges = []
        for s in spans:
            nodes.append({
                "id": s["span_id"],
                "name": s["name"],
                "kind": s["span_kind"],
                "duration_ms": s["duration_ms"],
                "status": s["status"]
            })
            if s["parent_span_id"]:
                edges.append({
                    "source": s["parent_span_id"],
                    "target": s["span_id"]
                })
                
        return {"nodes": nodes, "edges": edges}
    except Exception as e:
        logger.error(f"Failed to compile trace graph: {e}")
        raise HTTPException(status_code=500, detail=str(e))

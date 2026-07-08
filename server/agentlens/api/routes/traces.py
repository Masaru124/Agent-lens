import json
import logging
import redis
from fastapi import APIRouter, Request, HTTPException, status
from agentlens.core.models import IngestionBatch
from agentlens.config import settings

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

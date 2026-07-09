import json
import logging
import redis
from fastapi import APIRouter, Request, HTTPException, status
from agentlens.config import settings
from agentlens.ingestion.otlp_parser import parse_otlp_payload

router = APIRouter(prefix="/v1")
logger = logging.getLogger("agentlens.api.otlp")

# Connect to Redis
redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

@router.post("/otlp/v1/traces", status_code=status.HTTP_202_ACCEPTED)
async def ingest_otlp_http(request: Request):
    project_id = getattr(request.state, "project_id", "default")
    
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")
        
    try:
        traces = parse_otlp_payload(body, project_id)
        if not traces:
            return {"status": "ignored", "message": "No valid traces found in OTLP payload"}
            
        # Queue the parsed internal trace structure for background processing
        batch_payload = {"batch": traces}
        redis_client.rpush("agentlens:ingestion_queue", json.dumps(batch_payload))
        
        return {"status": "accepted", "message": "OTLP traces queued for processing"}
    except Exception as e:
        logger.error(f"Failed to process OTLP payload: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process OTLP payload: {str(e)}")

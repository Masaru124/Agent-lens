import logging
from fastapi import APIRouter, Request, HTTPException, status
from agentlens.core.clickhouse import ch_manager

router = APIRouter(prefix="/v1")
logger = logging.getLogger("agentlens.api.feedback")

@router.post("/traces/{trace_id}/feedback")
async def submit_feedback(trace_id: str, payload: dict, request: Request):
    score = payload.get("score")
    text = payload.get("text", "")
    project_id = getattr(request.state, "project_id", "default")
    
    query = """
        ALTER TABLE traces
        UPDATE user_feedback_score = %(score)s, user_feedback_text = %(text)s
        WHERE trace_id = %(trace_id)s AND project_id = %(project_id)s
    """
    try:
        ch_manager.client.command(query, {
            "score": score,
            "text": text,
            "trace_id": trace_id,
            "project_id": project_id
        })
        return {"status": "ok", "message": "Feedback submitted successfully"}
    except Exception as e:
        logger.error(f"Failed to submit trace feedback: {e}")
        raise HTTPException(status_code=500, detail=str(e))

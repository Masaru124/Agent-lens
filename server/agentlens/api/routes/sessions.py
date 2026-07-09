import logging
from fastapi import APIRouter, Request, HTTPException
from agentlens.core.clickhouse import ch_manager

router = APIRouter(prefix="/v1")
logger = logging.getLogger("agentlens.api.sessions")

@router.get("/sessions")
async def list_sessions(request: Request, limit: int = 50, offset: int = 0):
    project_id = getattr(request.state, "project_id", "default")
    
    query = """
        SELECT 
            session_id, 
            count() as trace_count, 
            sum(total_cost_usd) as total_cost_usd, 
            min(start_time) as first_seen, 
            max(end_time) as last_seen 
        FROM traces 
        WHERE project_id = %(project_id)s AND session_id != '' 
        GROUP BY session_id 
        ORDER BY last_seen DESC 
        LIMIT %(limit)s OFFSET %(offset)s
    """
    try:
        sessions = ch_manager.query_as_dicts(query, {
            "project_id": project_id,
            "limit": limit,
            "offset": offset
        })
        return sessions
    except Exception as e:
        logger.error(f"Failed to query sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions/{session_id}/traces")
async def get_session_traces(session_id: str, request: Request):
    project_id = getattr(request.state, "project_id", "default")
    
    query = """
        SELECT * FROM traces 
        WHERE session_id = %(session_id)s AND project_id = %(project_id)s 
        ORDER BY start_time ASC
    """
    try:
        traces = ch_manager.query_as_dicts(query, {
            "session_id": session_id,
            "project_id": project_id
        })
        return traces
    except Exception as e:
        logger.error(f"Failed to query session traces: {e}")
        raise HTTPException(status_code=500, detail=str(e))

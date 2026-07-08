from fastapi import APIRouter

router = APIRouter(prefix="/v1")

@router.get("/sessions")
async def list_sessions():
    return []

@router.get("/sessions/{session_id}/traces")
async def get_session_traces(session_id: str):
    return []

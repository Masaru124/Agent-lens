from fastapi import APIRouter

router = APIRouter(prefix="/v1")

@router.get("/spans/{span_id}")
async def get_span(span_id: str):
    return {"span_id": span_id, "message": "Span retrieval placeholder"}

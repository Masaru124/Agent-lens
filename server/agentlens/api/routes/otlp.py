from fastapi import APIRouter

router = APIRouter(prefix="/v1")

@router.post("/otlp/v1/traces")
async def ingest_otlp_http():
    return {"message": "OTLP/HTTP ingestion placeholder"}

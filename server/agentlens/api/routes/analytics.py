from fastapi import APIRouter

router = APIRouter(prefix="/v1/analytics")

@router.get("/overview")
async def get_overview():
    return {"message": "overview placeholder"}

@router.get("/cost-by-model")
async def get_cost_by_model():
    return {}

@router.get("/latency-distribution")
async def get_latency_distribution():
    return {}

@router.get("/error-rate")
async def get_error_rate():
    return {}

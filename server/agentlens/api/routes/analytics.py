import logging
from fastapi import APIRouter, Request, HTTPException
from agentlens.core.clickhouse import ch_manager

router = APIRouter(prefix="/v1/analytics")
logger = logging.getLogger("agentlens.api.analytics")

@router.get("/overview")
async def get_overview(request: Request):
    project_id = getattr(request.state, "project_id", "default")
    
    query = """
        SELECT 
            count() as total_traces,
            coalesce(sum(total_cost_usd), 0.0) as total_cost,
            coalesce(sum(total_tokens), 0) as total_tokens,
            coalesce(avg(duration_ms), 0.0) as avg_latency,
            if(count() > 0, countIf(status = 'ERROR') / count(), 0.0) as error_rate
        FROM traces 
        WHERE project_id = %(project_id)s
    """
    try:
        results = ch_manager.query_as_dicts(query, {"project_id": project_id})
        return results[0] if results else {
            "total_traces": 0,
            "total_cost": 0.0,
            "total_tokens": 0,
            "avg_latency": 0.0,
            "error_rate": 0.0
        }
    except Exception as e:
        logger.error(f"Failed to fetch analytics overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/cost-by-model")
async def get_cost_by_model(request: Request):
    project_id = getattr(request.state, "project_id", "default")
    
    query = """
        SELECT 
            model,
            coalesce(sum(cost_usd), 0.0) as total_cost_usd,
            coalesce(sum(total_tokens), 0) as total_tokens
        FROM spans
        WHERE project_id = %(project_id)s AND span_kind = 'LLM' AND model != ''
        GROUP BY model
        ORDER BY total_cost_usd DESC
    """
    try:
        results = ch_manager.query_as_dicts(query, {"project_id": project_id})
        return results
    except Exception as e:
        logger.error(f"Failed to fetch cost-by-model: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/latency-distribution")
async def get_latency_distribution(request: Request):
    project_id = getattr(request.state, "project_id", "default")
    
    query = """
        SELECT 
            coalesce(quantile(0.50)(duration_ms), 0.0) as p50,
            coalesce(quantile(0.90)(duration_ms), 0.0) as p90,
            coalesce(quantile(0.99)(duration_ms), 0.0) as p99
        FROM traces
        WHERE project_id = %(project_id)s
    """
    try:
        results = ch_manager.query_as_dicts(query, {"project_id": project_id})
        return results[0] if results else {"p50": 0.0, "p90": 0.0, "p99": 0.0}
    except Exception as e:
        logger.error(f"Failed to fetch latency distribution: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/error-rate")
async def get_error_rate(request: Request):
    project_id = getattr(request.state, "project_id", "default")
    
    query = """
        SELECT 
            toStartOfDay(start_time) as date,
            count() as total,
            countIf(status = 'ERROR') as errors,
            if(count() > 0, countIf(status = 'ERROR') / count(), 0.0) as rate
        FROM traces
        WHERE project_id = %(project_id)s
        GROUP BY date
        ORDER BY date ASC
    """
    try:
        results = ch_manager.query_as_dicts(query, {"project_id": project_id})
        # Format the ClickHouse date object as string for JSON response
        for r in results:
            if hasattr(r["date"], "isoformat"):
                r["date"] = r["date"].isoformat()
            else:
                r["date"] = str(r["date"])
        return results
    except Exception as e:
        logger.error(f"Failed to fetch error-rate trends: {e}")
        raise HTTPException(status_code=500, detail=str(e))

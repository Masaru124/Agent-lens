import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from agentlens.api.middleware.auth import APIKeyAuthMiddleware
from agentlens.api.routes import traces, spans, sessions, analytics, projects, feedback, otlp
from agentlens.api.websocket import live_traces
from agentlens.core.sqlite import sqlite_manager
from agentlens.core.clickhouse import ch_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agentlens.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up AgentLens Server...")
    
    # SQLite Migrations
    sqlite_migration = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "migrations", "sqlite", "001_initial.sql")
    )
    if os.path.exists(sqlite_migration):
        await sqlite_manager.init_db(sqlite_migration)
    else:
        logger.warning(f"SQLite migration file not found at {sqlite_migration}")
        
    # ClickHouse Migrations
    clickhouse_migration = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "migrations", "clickhouse", "001_initial.sql")
    )
    if os.path.exists(clickhouse_migration):
        try:
            ch_manager.init_db(clickhouse_migration)
        except Exception as e:
            # We catch this so the server can start up even if ClickHouse is not immediately up
            logger.error(f"Could not initialize ClickHouse database at startup: {e}")
    else:
        logger.warning(f"ClickHouse migration file not found at {clickhouse_migration}")
        
    # Start Redis Pub/Sub listener background task
    import asyncio
    from agentlens.api.websocket.live_traces import redis_pubsub_listener
    pubsub_task = asyncio.create_task(redis_pubsub_listener())
    
    yield
    
    logger.info("Shutting down AgentLens Server...")
    pubsub_task.cancel()
    try:
        await pubsub_task
    except asyncio.CancelledError:
        pass

app = FastAPI(
    title="AgentLens API",
    description="Framework-agnostic, self-hosted AI agent observability backend",
    version="0.1.0",
    lifespan=lifespan
)

from fastapi.middleware.cors import CORSMiddleware

# Setup Middlewares
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # MVP allow all, can be configured later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(APIKeyAuthMiddleware)

# Include Routers
app.include_router(traces.router, prefix="/api")
app.include_router(spans.router, prefix="/api")
app.include_router(sessions.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(projects.router, prefix="/api")
app.include_router(feedback.router, prefix="/api")
app.include_router(otlp.router, prefix="/api")
app.include_router(live_traces.router)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "agentlens-server"}

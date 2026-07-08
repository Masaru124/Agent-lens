import asyncio
import json
import logging
import redis.asyncio as aioredis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List, Dict
from agentlens.config import settings

router = APIRouter(prefix="/ws/v1")
logger = logging.getLogger("agentlens.ws")

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, project_id: str):
        await websocket.accept()
        if project_id not in self.active_connections:
            self.active_connections[project_id] = []
        self.active_connections[project_id].append(websocket)
        logger.info(f"WebSocket client connected to project: {project_id}")

    def disconnect(self, websocket: WebSocket, project_id: str):
        if project_id in self.active_connections:
            if websocket in self.active_connections[project_id]:
                self.active_connections[project_id].remove(websocket)
            if not self.active_connections[project_id]:
                del self.active_connections[project_id]
        logger.info(f"WebSocket client disconnected from project: {project_id}")

    async def broadcast_to_project(self, project_id: str, message: dict):
        if project_id in self.active_connections:
            for connection in self.active_connections[project_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.warning(f"Failed to send websocket message to client: {e}")

manager = ConnectionManager()

async def redis_pubsub_listener():
    """
    Subscribes to Redis Pub/Sub channel and broadcasts to WebSocket connections.
    """
    logger.info("Starting Redis Pub/Sub WebSocket listener...")
    r = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    pubsub = r.pubsub()
    await pubsub.subscribe("agentlens:live_traces")
    
    try:
        async for message in pubsub.listen():
            if message and message["type"] == "message":
                try:
                    trace_data = json.loads(message["data"])
                    project_id = trace_data.get("project_id", "default")
                    await manager.broadcast_to_project(project_id, trace_data)
                except Exception as parse_ex:
                    logger.error(f"Error parsing pubsub trace message: {parse_ex}")
    except asyncio.CancelledError:
        logger.info("Redis Pub/Sub WebSocket listener cancelled.")
    except Exception as e:
        logger.error(f"Error in Redis Pub/Sub WebSocket listener: {e}", exc_info=True)
    finally:
        await pubsub.unsubscribe("agentlens:live_traces")
        await pubsub.close()

@router.websocket("/traces/live")
async def websocket_endpoint(websocket: WebSocket, project_id: str = "default"):
    await manager.connect(websocket, project_id)
    try:
        while True:
            # Maintain connection
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, project_id)

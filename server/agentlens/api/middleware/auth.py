from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response
import logging
from agentlens.core.sqlite import sqlite_manager

logger = logging.getLogger("agentlens.auth")

class APIKeyAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            path = request.url.path
            
            # Bypass auth for documentation, health check, and websocket connections
            if (
                path in ["/health", "/docs", "/redoc", "/openapi.json"]
                or path.startswith("/ws/")
                or request.method == "OPTIONS"
            ):
                return await call_next(request)
                
            api_key = request.headers.get("X-API-Key")
            if not api_key:
                return Response(
                    content='{"detail": "Missing X-API-Key header"}',
                    status_code=401,
                    media_type="application/json"
                )
                
            # Verify key
            client_info = await sqlite_manager.verify_api_key(api_key)
            if not client_info:
                return Response(
                    content='{"detail": "Invalid X-API-Key"}',
                    status_code=401,
                    media_type="application/json"
                )
                
            # Attach project metadata to request state
            request.state.project_id = client_info["project_id"]
            request.state.permissions = client_info["permissions"]
            
            return await call_next(request)
        except Exception as e:
            logger.error(f"Unhandled error in APIKeyAuthMiddleware: {e}", exc_info=True)
            return Response(
                content='{"detail": "Internal Server Error in authentication"}',
                status_code=500,
                media_type="application/json"
            )

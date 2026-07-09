import uuid
import secrets
import bcrypt
import aiosqlite
import logging
from fastapi import APIRouter, Request, HTTPException, status
from agentlens.config import settings

router = APIRouter(prefix="/v1")
logger = logging.getLogger("agentlens.api.projects")

@router.post("/projects", status_code=status.HTTP_201_CREATED)
async def create_project(payload: dict):
    name = payload.get("name")
    if not name:
        raise HTTPException(status_code=400, detail="Project name is required")
        
    project_id = str(uuid.uuid4())
    master_key = f"al_pk_{secrets.token_hex(16)}"
    
    # Hash the master key to store in api_keys
    hashed = bcrypt.hashpw(master_key.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    
    try:
        async with aiosqlite.connect(settings.SQLITE_PATH) as db:
            # Insert project metadata
            await db.execute(
                "INSERT INTO projects (id, name, api_key, settings) VALUES (?, ?, ?, ?)",
                (project_id, name, master_key, '{}')
            )
            # Create a default API key record
            await db.execute(
                "INSERT INTO api_keys (id, project_id, key_hash, name, permissions) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), project_id, hashed, "Default Key", "admin")
            )
            await db.commit()
            
        return {
            "project_id": project_id,
            "name": name,
            "api_key": master_key
        }
    except Exception as e:
        logger.error(f"Failed to create project: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects")
async def list_projects():
    try:
        async with aiosqlite.connect(settings.SQLITE_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT id, name, created_at FROM projects") as cursor:
                rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    except Exception as e:
        logger.error(f"Failed to list projects: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/projects/{id}/api-keys")
async def generate_api_key(id: str, payload: dict):
    key_name = payload.get("name", "New Key")
    permissions = payload.get("permissions", "write")
    
    try:
        async with aiosqlite.connect(settings.SQLITE_PATH) as db:
            # Check if project exists
            async with db.execute("SELECT id FROM projects WHERE id = ?", (id,)) as cursor:
                if not await cursor.fetchone():
                    raise HTTPException(status_code=404, detail="Project not found")
                    
            # Generate new key
            new_key = f"al_pk_{secrets.token_hex(16)}"
            hashed = bcrypt.hashpw(new_key.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
            
            key_id = str(uuid.uuid4())
            await db.execute(
                "INSERT INTO api_keys (id, project_id, key_hash, name, permissions) VALUES (?, ?, ?, ?, ?)",
                (key_id, id, hashed, key_name, permissions)
            )
            await db.commit()
            
        return {
            "key_id": key_id,
            "api_key": new_key,
            "name": key_name,
            "permissions": permissions
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate API key: {e}")
        raise HTTPException(status_code=500, detail=str(e))

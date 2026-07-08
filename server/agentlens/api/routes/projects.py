from fastapi import APIRouter

router = APIRouter(prefix="/v1")

@router.post("/projects")
async def create_project():
    return {"message": "Project creation placeholder"}

@router.get("/projects")
async def list_projects():
    return []

@router.post("/projects/{id}/api-keys")
async def generate_api_key(id: str):
    return {"project_id": id, "api_key": "al_pk_placeholder"}

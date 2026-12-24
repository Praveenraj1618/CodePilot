from fastapi import APIRouter, HTTPException
from app.repository.scanner import RepositoryScanError, inspect_repository
from app.repository.schemas import RepositoryInspectRequest

router = APIRouter(prefix="/repositories", tags=["repositories"])

@router.post("/inspect")
async def inspect_repository_endpoint(request: RepositoryInspectRequest) -> dict:
    """Statically inspect a Python repository inside the configured workspace."""
    try:
        return inspect_repository(request.repository_path)
    except RepositoryScanError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

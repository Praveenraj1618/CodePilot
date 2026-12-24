from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter()


@router.get("/project", tags=["project"])
async def project_info() -> dict[str, str]:
    settings = get_settings()
    return {
        "name": settings.app_name,
        "status": "scaffold-ready",
        "message": "CodePilot API is running. Repository inspection is the next implementation milestone.",
    }

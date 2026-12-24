from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(tags=["dashboard"])
DASHBOARD_FILE = Path(__file__).resolve().parents[3] / "frontend" / "index.html"


@router.get("/", include_in_schema=False)
async def dashboard() -> FileResponse:
    return FileResponse(DASHBOARD_FILE)

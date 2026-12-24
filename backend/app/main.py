from fastapi import FastAPI

from app.api.routes import router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description=(
        "An agentic framework for execution-guided software debugging "
        "and iterative code repair."
    ),
    version="0.1.0",
    debug=settings.debug,
)

app.include_router(router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "application": settings.app_name}

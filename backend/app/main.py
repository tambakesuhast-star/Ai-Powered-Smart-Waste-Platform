from contextlib import asynccontextmanager
import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1 import (
    admin,
    ai,
    auth,
    business,
    collections,
    collectors,
    community,
    education,
    facilities,
    marketplace,
    notifications,
    reports,
    users,
    waste,
)
from app.core.config import get_settings
from app.core.rate_limit import SlidingWindowRateLimitMiddleware
from app.db.base import Base
from app.db.seed import seed_database
from app.db.session import SessionLocal, engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("wastewise")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.APP_NAME} API",
        description="WASTEWISE — Turn Waste Into Worth. Smart AI Waste Management Platform for India.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(SlidingWindowRateLimitMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected server error occurred. Please try again."},
        )

    app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")

    api_prefix = "/api/v1"
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(users.router, prefix=api_prefix)
    app.include_router(waste.router, prefix=api_prefix)
    app.include_router(ai.router, prefix=api_prefix)
    app.include_router(collections.router, prefix=api_prefix)
    app.include_router(collectors.router, prefix=api_prefix)
    app.include_router(facilities.router, prefix=api_prefix)
    app.include_router(marketplace.router, prefix=api_prefix)
    app.include_router(reports.router, prefix=api_prefix)
    app.include_router(community.router, prefix=api_prefix)
    app.include_router(education.router, prefix=api_prefix)
    app.include_router(business.router, prefix=api_prefix)
    app.include_router(notifications.router, prefix=api_prefix)
    app.include_router(admin.router, prefix=api_prefix)

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "tagline": settings.APP_TAGLINE,
            "gemini_configured": settings.gemini_configured,
            "payment_processing_enabled": settings.PAYMENT_GATEWAY_ENABLED,
        }

    # Serve built React frontend as a single-service deploy when web/dist exists
    web_dist = Path(__file__).resolve().parent.parent.parent / "web" / "dist"
    if web_dist.is_dir():
        assets_dir = web_dist / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="web-assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str):
            if full_path.startswith(("api/", "uploads/", "docs", "redoc", "openapi.json", "health")):
                raise HTTPException(status_code=404, detail="Not found")
            candidate = (web_dist / full_path).resolve()
            if full_path and candidate.is_file() and web_dist in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(web_dist / "index.html")

    return app


app = create_app()

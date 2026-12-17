from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.health import router as health_router
from .api.dashboard import router as dashboard_router
from .api.mycofield import router as mycofield_router
from .api.datasets import router as datasets_router
from .core.config import settings
from .core.database import Base, engine
from .models import contamination, datasets, growth, mycofield, sensor  # noqa: F401

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router, prefix=f"{settings.api_prefix}/v1")
    app.include_router(dashboard_router, prefix="")
    app.include_router(mycofield_router, prefix="")
    app.include_router(datasets_router, prefix="")
    app.mount("/static", StaticFiles(directory=str(BASE_DIR.parent / "dashboard" / "static")), name="static")
    return app


app = create_app()
Base.metadata.create_all(bind=engine)

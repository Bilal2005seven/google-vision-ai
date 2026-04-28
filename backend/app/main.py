from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.health import router as health_router
from app.api.routes.datasets import router as datasets_router
from app.api.routes.models import router as models_router
from app.api.routes.mitigation import router as mitigation_router
from app.api.routes.reports import router as reports_router


def create_app() -> FastAPI:
    app = FastAPI(title="Unbiased AI Decision", version="0.1.0")

    # MVP default: allow local frontend dev. Tighten in production.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router, prefix="/api", tags=["health"])
    app.include_router(datasets_router, prefix="/api/datasets", tags=["datasets"])
    app.include_router(models_router, prefix="/api/models", tags=["models"])
    app.include_router(mitigation_router, prefix="/api/mitigation", tags=["mitigation"])
    app.include_router(reports_router, prefix="/api/reports", tags=["reports"])
    return app


app = create_app()


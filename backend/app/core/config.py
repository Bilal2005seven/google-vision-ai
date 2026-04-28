from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = "local"

    # Artifact storage (local MVP)
    uploads_dir: str = "backend/data/uploads"
    reports_dir: str = "backend/data/reports"

    # Security defaults
    max_upload_mb: int = 50
    allowed_upload_mime_types: tuple[str, ...] = ("text/csv", "application/vnd.ms-excel")

    # Frontend dev server
    cors_allow_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "*",
    )


settings = Settings()


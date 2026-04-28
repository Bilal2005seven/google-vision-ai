from app.core.config import settings


def validate_csv_upload_content_type(content_type: str | None) -> bool:
    if not content_type:
        return False
    return content_type.split(";")[0].strip().lower() in set(settings.allowed_upload_mime_types)


import json
from pathlib import Path
from typing import Any

import aiofiles
from fastapi import UploadFile

from app.core.config import settings


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


async def save_upload_csv(file: UploadFile, *, job_id: str) -> str:
    """
    Saves uploaded CSV to local disk for subsequent analysis jobs.
    Returns the absolute file path as a string.
    """
    uploads_dir = Path(settings.uploads_dir)
    _ensure_dir(uploads_dir)

    ext = ".csv"
    dest = uploads_dir / f"{job_id}{ext}"

    async with aiofiles.open(dest, "wb") as out:
        while True:
            chunk = await file.read(1024 * 1024)  # 1MB
            if not chunk:
                break
            await out.write(chunk)

    return str(dest)


def save_report_json(*, report_id: str, data: dict[str, Any]) -> str:
    reports_dir = Path(settings.reports_dir)
    _ensure_dir(reports_dir)

    dest = reports_dir / f"{report_id}.json"
    dest.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return str(dest)


def load_report_json(*, report_id: str) -> dict[str, Any]:
    reports_dir = Path(settings.reports_dir)
    dest = reports_dir / f"{report_id}.json"
    return json.loads(dest.read_text(encoding="utf-8"))


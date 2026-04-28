from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse

from app.services.reporting.filesystem_store import load_report_json
from app.services.reporting.export import export_report_csv

router = APIRouter()


@router.get("/{report_id}")
async def get_report(report_id: str, request: Request):
    try:
        data = load_report_json(report_id=report_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Report not found.")
    return data


@router.get("/{report_id}/download")
async def get_report_download_url(
    report_id: str,
    format: str = Query("csv", pattern="^(csv|pdf)$"),
):
    # Frontend expects a JSON object { url: string } then opens it.
    return {"url": f"/api/reports/{report_id}/download-file?format={format}"}


@router.get("/{report_id}/download-file")
async def download_report_file(
    report_id: str,
    format: str = Query("csv", pattern="^(csv|pdf)$"),
):
    try:
        meta = load_report_json(report_id=report_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Report not found.")

    csv_path = meta.get("csv_path")
    pdf_path = meta.get("pdf_path")
    path = csv_path if format == "csv" else pdf_path

    if format == "csv" and not path:
        # Generate a CSV from the stored JSON report on demand.
        path = export_report_csv(report_id=report_id, report_data=meta)

    if not path:
        raise HTTPException(status_code=404, detail=f"No {format.upper()} download available for this report.")

    file_path = Path(path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"File missing: {file_path}")

    return FileResponse(
        file_path,
        filename=f"{report_id}.{format}",
        media_type="text/csv" if format == "csv" else "application/pdf",
    )


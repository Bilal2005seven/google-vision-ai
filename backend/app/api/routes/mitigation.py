from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile

from app.api.deps import get_job_manager
from app.core.security import validate_csv_upload_content_type
from app.domain.schemas import JobCreateResponse, JobProgressResponse
from app.jobs.manager import JobManager
from app.jobs.worker import run_postprocess_mitigation
from app.services.reporting.filesystem_store import save_upload_csv

router = APIRouter()


@router.post("/postprocess-threshold", response_model=JobCreateResponse)
async def create_postprocess_mitigation_job(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    sensitive_attributes: str = Form(...),
    y_true_column: str = Form(...),
    y_score_column: str = Form(...),
    constraints: str = Form("equalized_odds"),
    job_manager: JobManager = Depends(get_job_manager),
) -> JobCreateResponse:
    if file.content_type and not validate_csv_upload_content_type(file.content_type):
        raise HTTPException(status_code=400, detail="Only CSV uploads are supported.")

    # For MVP scaffolding, we accept sensitive_attributes as comma-separated text.
    sensitive = [x.strip() for x in sensitive_attributes.split(",") if x.strip()]
    if not sensitive:
        raise HTTPException(status_code=400, detail="sensitive_attributes is required.")

    payload: dict[str, Any] = {
        "file_path": "",
        "sensitive_attributes": sensitive,
        "y_true_column": y_true_column,
        "y_score_column": y_score_column,
        "constraints": constraints,
    }

    job_id = job_manager.create_job(
        job_type="postprocess_mitigation",
        background_tasks=background_tasks,
        handler=run_postprocess_mitigation,
        handler_args=(payload, job_manager),
    )
    payload["file_path"] = await save_upload_csv(file, job_id=job_id)
    return JobCreateResponse(job_id=job_id)


@router.get("/postprocess-threshold/{job_id}", response_model=JobProgressResponse)
async def get_postprocess_mitigation_job(
    job_id: str,
    job_manager: JobManager = Depends(get_job_manager),
) -> JobProgressResponse:
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    return JobProgressResponse(
        job_id=job_id,
        status=job.status,  # type: ignore[arg-type]
        result=job.result,
        error=job.error,
    )


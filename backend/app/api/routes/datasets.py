import json
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile

from app.api.deps import get_job_manager
from app.core.security import validate_csv_upload_content_type
from app.domain.schemas import BiasDatasetAnalyzeResponse, JobCreateResponse, JobProgressResponse
from app.jobs.manager import JobManager
from app.jobs.worker import run_dataset_bias_analysis
from app.services.reporting.filesystem_store import save_upload_csv

router = APIRouter()


@router.post("/bias-analysis", response_model=JobCreateResponse)
async def create_bias_analysis_job(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    sensitive_attributes: str = Form(...),
    label_column: str | None = Form(None),
    positive_label: str | None = Form(None),
    job_manager: JobManager = Depends(get_job_manager),
) -> JobCreateResponse:
    if file.content_type and not validate_csv_upload_content_type(file.content_type):
        raise HTTPException(status_code=400, detail="Only CSV uploads are supported.")

    try:
        sensitive = json.loads(sensitive_attributes)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid sensitive_attributes JSON: {e}")

    if not isinstance(sensitive, list) or not all(isinstance(x, str) for x in sensitive):
        raise HTTPException(status_code=400, detail="sensitive_attributes must be a JSON list of strings.")

    payload: dict[str, Any] = {
        "file_path": "",
        "sensitive_attributes": sensitive,
        "label_column": label_column,
        "positive_label": float(positive_label) if positive_label is not None else None,
    }

    # Use job_manager directly to obtain job_id, then save upload, then set payload.
    # JobManager currently schedules handler_args immediately; so we include the same payload object
    # and mutate it after save (safe here because payload is a dict reference).
    job_id = job_manager.create_job(
        job_type="dataset_bias_analysis",
        background_tasks=background_tasks,
        handler=run_dataset_bias_analysis,
        handler_args=(payload, job_manager),
    )

    payload["file_path"] = await save_upload_csv(file, job_id=job_id)
    return JobCreateResponse(job_id=job_id)


@router.get("/bias-analysis/{job_id}", response_model=JobProgressResponse)
async def get_bias_analysis_job(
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


@router.get("/bias-analysis/{job_id}/report", response_model=BiasDatasetAnalyzeResponse)
async def get_bias_analysis_report_for_job(
    job_id: str,
    job_manager: JobManager = Depends(get_job_manager),
) -> BiasDatasetAnalyzeResponse:
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return BiasDatasetAnalyzeResponse(
        report_id=job.result.get("report_id") if isinstance(job.result, dict) else None,  # type: ignore[union-attr]
        summary=job.result.get("summary") if isinstance(job.result, dict) else None,  # type: ignore[union-attr]
    )


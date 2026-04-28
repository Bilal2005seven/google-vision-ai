import json
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile

from app.api.deps import get_job_manager
from app.core.security import validate_csv_upload_content_type
from app.domain.schemas import JobCreateResponse, JobProgressResponse
from app.jobs.manager import JobManager
from app.jobs.worker import run_model_fairness_evaluate
from app.services.reporting.filesystem_store import save_upload_csv

router = APIRouter()


@router.post("/fairness-evaluate", response_model=JobCreateResponse)
async def create_fairness_evaluate_job(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    sensitive_attributes: str = Form(...),
    y_true_column: str = Form(...),
    y_pred_column: str | None = Form(None),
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
        "y_true_column": y_true_column,
        "y_pred_column": y_pred_column or None,
        "positive_label": float(positive_label) if positive_label is not None and positive_label != "" else None,
    }

    job_id = job_manager.create_job(
        job_type="model_fairness_evaluate",
        background_tasks=background_tasks,
        handler=run_model_fairness_evaluate,
        handler_args=(payload, job_manager),
    )

    payload["file_path"] = await save_upload_csv(file, job_id=job_id)
    return JobCreateResponse(job_id=job_id)


@router.get("/fairness-evaluate/{job_id}", response_model=JobProgressResponse)
async def get_fairness_evaluate_job(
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


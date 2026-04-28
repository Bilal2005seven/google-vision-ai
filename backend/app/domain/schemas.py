from typing import Any, Literal, Optional

from pydantic import BaseModel


class JobStatus(str):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"


class JobCreateResponse(BaseModel):
    job_id: str


class JobProgressResponse(BaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    progress: Optional[float] = None  # 0..1 when available
    result: Optional[Any] = None
    error: Optional[str] = None


class BiasDatasetAnalyzeResponse(BaseModel):
    report_id: Optional[str] = None
    summary: Optional[dict[str, Any]] = None


class ModelFairnessEvaluateResponse(BaseModel):
    report_id: Optional[str] = None
    metrics: Optional[dict[str, Any]] = None
    group_confusion: Optional[list[dict[str, Any]]] = None


class PostprocessMitigationResponse(BaseModel):
    report_id: Optional[str] = None
    before: Optional[dict[str, Any]] = None
    after: Optional[dict[str, Any]] = None


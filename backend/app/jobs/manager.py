import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable
from uuid import uuid4

from fastapi import BackgroundTasks


JobHandler = Callable[..., Any]


@dataclass
class JobRecord:
    job_type: str
    status: str  # queued|running|completed|failed
    created_at: str
    updated_at: str
    result: Any = None
    error: str | None = None


class JobManager:
    """
    MVP in-memory job manager.

    For production you would swap this with a persistent job queue (Celery/RQ) + DB storage.
    """

    def __init__(self) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._lock = threading.Lock()

    def create_job(
        self,
        *,
        job_type: str,
        background_tasks: BackgroundTasks,
        handler: JobHandler,
        handler_args: tuple[Any, ...],
    ) -> str:
        job_id = str(uuid4())
        now = datetime.now(timezone.utc).isoformat()

        with self._lock:
            self._jobs[job_id] = JobRecord(
                job_type=job_type,
                status="queued",
                created_at=now,
                updated_at=now,
            )

        # Schedule background work after response is returned.
        background_tasks.add_task(handler, job_id, *handler_args)
        return job_id

    def get_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._jobs.get(job_id)

    def set_status(self, job_id: str, status: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            job.status = status
            job.updated_at = now

    def set_result(self, job_id: str, result: Any) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            job.result = result
            job.status = "completed"
            job.updated_at = now
            job.error = None

    def set_error(self, job_id: str, error: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            job.status = "failed"
            job.error = error
            job.updated_at = now


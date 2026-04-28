from functools import lru_cache

from app.jobs.manager import JobManager


@lru_cache(maxsize=1)
def get_job_manager() -> JobManager:
    return JobManager()


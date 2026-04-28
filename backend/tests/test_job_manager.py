from app.jobs.manager import JobManager, JobRecord


def test_job_manager_lifecycle() -> None:
    manager = JobManager()
    job_id = "job-1"

    manager._jobs[job_id] = JobRecord(  # type: ignore[attr-defined]
        job_type="test",
        status="queued",
        created_at="now",
        updated_at="now",
    )

    manager.set_status(job_id, "running")
    rec = manager.get_job(job_id)
    assert rec is not None
    assert rec.status == "running"

    manager.set_result(job_id, {"ok": True})
    rec = manager.get_job(job_id)
    assert rec is not None
    assert rec.status == "completed"
    assert rec.result == {"ok": True}
    assert rec.error is None


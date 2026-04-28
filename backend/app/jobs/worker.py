from __future__ import annotations

from typing import Any

from app.jobs.manager import JobManager


def run_dataset_bias_analysis(job_id: str, payload: dict[str, Any], job_manager: JobManager) -> None:
    job_manager.set_status(job_id, "running")
    try:
        # Lazy import so scaffolding doesn't require engines during early development.
        from app.services.dataset_analysis.imbalance import analyze_dataset_bias

        result = analyze_dataset_bias(payload)
        job_manager.set_result(job_id, result)
    except Exception as e:  # noqa: BLE001
        job_manager.set_error(job_id, f"{type(e).__name__}: {e}")


def run_model_fairness_evaluate(job_id: str, payload: dict[str, Any], job_manager: JobManager) -> None:
    job_manager.set_status(job_id, "running")
    try:
        from app.services.fairness_analysis.fairlearn_metrics import evaluate_model_fairness

        result = evaluate_model_fairness(payload)
        job_manager.set_result(job_id, result)
    except Exception as e:  # noqa: BLE001
        job_manager.set_error(job_id, f"{type(e).__name__}: {e}")


def run_postprocess_mitigation(job_id: str, payload: dict[str, Any], job_manager: JobManager) -> None:
    job_manager.set_status(job_id, "running")
    try:
        from app.services.mitigation.postprocessing import postprocess_threshold

        result = postprocess_threshold(payload)
        job_manager.set_result(job_id, result)
    except Exception as e:  # noqa: BLE001
        job_manager.set_error(job_id, f"{type(e).__name__}: {e}")


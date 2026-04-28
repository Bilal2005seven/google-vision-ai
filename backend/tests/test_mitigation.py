from pathlib import Path

import pandas as pd

from app.core.config import settings
from app.services.mitigation.postprocessing import postprocess_threshold


def test_postprocess_threshold_returns_before_after(tmp_path: Path) -> None:
    csv_path = tmp_path / "scores.csv"
    report_dir = tmp_path / "reports"

    df = pd.DataFrame(
        {
            "group": [0, 0, 0, 1, 1, 1, 0, 1],
            "y_true": [1, 0, 1, 0, 1, 0, 0, 1],
            "score": [0.9, 0.2, 0.6, 0.1, 0.8, 0.4, 0.3, 0.7],
        }
    )
    df.to_csv(csv_path, index=False)

    settings.reports_dir = str(report_dir)

    result = postprocess_threshold(
        {
            "file_path": str(csv_path),
            "sensitive_attributes": ["group"],
            "y_true_column": "y_true",
            "y_score_column": "score",
            "constraints": "equalized_odds",
            "positive_label": 1,
        }
    )

    assert result["status"] == "completed"
    assert "before" in result and "after" in result
    assert "metrics" in result["before"]
    assert "metrics" in result["after"]
    assert result["report_id"]
    assert (report_dir / f"{result['report_id']}.json").exists()


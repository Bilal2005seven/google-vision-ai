from pathlib import Path

import pandas as pd

from app.core.config import settings
from app.services.fairness_analysis.fairlearn_metrics import evaluate_model_fairness


def test_model_fairness_evaluate_returns_metrics(tmp_path: Path) -> None:
    csv_path = tmp_path / "preds.csv"
    report_dir = tmp_path / "reports"

    # Use numeric sensitive attr to keep AIF360 StandardDataset straightforward.
    df = pd.DataFrame(
        {
            "group": [0, 0, 1, 1, 0, 1, 0, 1],
            "y_true": [1, 0, 1, 0, 1, 0, 0, 1],
            "y_pred": [1, 0, 0, 0, 1, 1, 0, 1],
        }
    )
    df.to_csv(csv_path, index=False)

    settings.reports_dir = str(report_dir)

    result = evaluate_model_fairness(
        {
            "file_path": str(csv_path),
            "sensitive_attributes": ["group"],
            "y_true_column": "y_true",
            "y_pred_column": "y_pred",
            "positive_label": 1,
        }
    )

    assert result["status"] == "completed"
    assert "metrics" in result
    assert "demographic_parity_difference" in result["metrics"]
    assert isinstance(result.get("group_confusion"), list)
    assert result["report_id"]
    assert (report_dir / f"{result['report_id']}.json").exists()


from pathlib import Path

import pandas as pd

from app.core.config import settings
from app.services.dataset_analysis.imbalance import analyze_dataset_bias


def test_dataset_bias_analysis_generates_report(tmp_path: Path) -> None:
    csv_path = tmp_path / "dataset.csv"
    report_dir = tmp_path / "reports"

    df = pd.DataFrame(
        {
            "gender": ["M", "F", "F", "M", "F"],
            "race": ["A", "A", "B", "B", "A"],
            "target": [1, 0, 1, 0, 1],
        }
    )
    df.to_csv(csv_path, index=False)

    # Redirect report persistence to temp dir
    settings.reports_dir = str(report_dir)

    result = analyze_dataset_bias(
        {
            "file_path": str(csv_path),
            "sensitive_attributes": ["gender", "race"],
            "label_column": "target",
            "positive_label": 1,
        }
    )

    assert result["status"] == "completed"
    assert "report_id" in result and result["report_id"]
    assert "dataset_bias" in result
    assert "class_imbalance" in result["dataset_bias"]

    report_file = report_dir / f"{result['report_id']}.json"
    assert report_file.exists()


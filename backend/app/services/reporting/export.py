from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from app.core.config import settings


def export_report_csv(*, report_id: str, report_data: dict[str, Any]) -> str:
    """
    Flatten supported report types into a single CSV file.

    The CSV is intended for quick downloads from the dashboard, not for perfect "schema" parity.
    """
    rows: list[dict[str, Any]] = []

    # Dataset bias reports
    dataset_bias = report_data.get("dataset_bias")
    if isinstance(dataset_bias, dict):
        distributions = dataset_bias.get("sensitive_attribute_distributions") or dataset_bias.get("sensitive_attribute_distribution")
        label_rates_by_group = dataset_bias.get("label_rates_by_group")

        # distributions: {attr: [ {group,count,proportion}, ... ] }
        if isinstance(distributions, dict):
            for attr, dist_list in distributions.items():
                if not isinstance(dist_list, list):
                    continue
                for item in dist_list:
                    if not isinstance(item, dict):
                        continue
                    rows.append(
                        {
                            "type": "distribution",
                            "attribute": attr,
                            **item,
                        }
                    )

        if isinstance(label_rates_by_group, dict):
            for attr, rates_list in label_rates_by_group.items():
                if not isinstance(rates_list, list):
                    continue
                for item in rates_list:
                    if not isinstance(item, dict):
                        continue
                    rows.append(
                        {
                            "type": "label_rate",
                            "attribute": attr,
                            **item,
                        }
                    )

        class_imbalance = dataset_bias.get("class_imbalance")
        if isinstance(class_imbalance, dict):
            rows.append({"type": "class_imbalance", **class_imbalance})

    # Model fairness reports
    group_confusion = report_data.get("group_confusion")
    if isinstance(group_confusion, list):
        for item in group_confusion:
            if not isinstance(item, dict):
                continue
            rows.append({"type": "group_confusion", **item})

    # Mitigation reports
    before = report_data.get("before")
    after = report_data.get("after")
    if isinstance(before, dict) and isinstance(after, dict):
        for phase_name, phase_data in [("before", before), ("after", after)]:
            phase_group_confusion = phase_data.get("group_confusion")
            if isinstance(phase_group_confusion, list):
                for item in phase_group_confusion:
                    if not isinstance(item, dict):
                        continue
                    rows.append({"type": "group_confusion", "phase": phase_name, **item})

    out_df = pd.DataFrame(rows)
    reports_dir = Path(settings.reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    dest = reports_dir / f"{report_id}.csv"
    out_df.to_csv(dest, index=False)
    return str(dest)


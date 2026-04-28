from __future__ import annotations

import uuid
from typing import Any

import pandas as pd

from app.services.reporting.filesystem_store import save_report_json


def _to_str_key(x: Any) -> str:
    if pd.isna(x):
        return "NaN"
    return str(x)


def _make_positive_mask(label_series: pd.Series, positive_label: float | None) -> pd.Series:
    """
    Convert a label column into a boolean "positive" mask.

    If `positive_label` is provided, it's treated as the positive class value.
    Otherwise we attempt to infer common binary encodings.
    """
    if positive_label is not None:
        # We try numeric comparison first, then fall back to string comparison.
        try:
            return pd.to_numeric(label_series, errors="coerce") == positive_label
        except Exception:  # noqa: BLE001
            return label_series.astype(str).str.lower() == str(positive_label).lower()

    # Infer binary positives when possible
    unique = set(label_series.dropna().unique().tolist())
    if unique.issubset({0, 1}) or unique.issubset({0.0, 1.0}):
        return pd.to_numeric(label_series, errors="coerce") == 1

    lowered = label_series.astype(str).str.lower()
    return lowered.isin({"1", "true", "yes", "y", "positive", "pos"})


def analyze_dataset_bias(payload: dict[str, Any]) -> dict[str, Any]:
    file_path = payload.get("file_path")
    sensitive_attributes: list[str] = payload.get("sensitive_attributes") or []
    label_column: str | None = payload.get("label_column")
    positive_label_raw = payload.get("positive_label")
    positive_label = float(positive_label_raw) if positive_label_raw is not None else None

    if not file_path:
        raise ValueError("file_path is required")
    if not sensitive_attributes:
        raise ValueError("sensitive_attributes is required")

    df = pd.read_csv(file_path)

    n_rows = int(len(df))
    charts: dict[str, Any] = {}
    distributions: dict[str, Any] = {}
    label_rates_by_group: dict[str, Any] = {}

    for col in sensitive_attributes:
        if col not in df.columns:
            raise ValueError(f"Missing sensitive attribute column: {col}")

        vc = df[col].value_counts(dropna=False)
        dist = [
            {
                "group": _to_str_key(idx),
                "count": int(cnt),
                "proportion": float(cnt / n_rows) if n_rows else 0.0,
            }
            for idx, cnt in vc.items()
        ]
        distributions[col] = dist

        if label_column and label_column in df.columns:
            pos_mask = _make_positive_mask(df[label_column], positive_label)
            grp = df.groupby(col, dropna=False)
            rates = []
            for group_value, sub in grp:
                denom = len(sub)
                pos = int(pos_mask.loc[sub.index].sum())
                rates.append(
                    {
                        "group": _to_str_key(group_value),
                        "positive_count": pos,
                        "total_count": int(denom),
                        "positive_rate": float(pos / denom) if denom else 0.0,
                    }
                )
            label_rates_by_group[col] = rates

    class_imbalance = None
    if label_column:
        if label_column not in df.columns:
            raise ValueError(f"Missing label column: {label_column}")
        pos_mask = _make_positive_mask(df[label_column], positive_label)
        pos_count = int(pos_mask.sum())
        neg_count = int(len(pos_mask) - pos_count)
        class_imbalance = {
            "positive_count": pos_count,
            "negative_count": neg_count,
            "positive_rate": float(pos_count / n_rows) if n_rows else 0.0,
        }

    report_id = str(uuid.uuid4())
    result: dict[str, Any] = {
        "status": "completed",
        "report_id": report_id,
        "summary": {
            "n_rows": n_rows,
            "sensitive_attributes": sensitive_attributes,
            "label_column": label_column,
            "positive_label": positive_label,
        },
        "dataset_bias": {
            "sensitive_attribute_distributions": distributions,
            "label_rates_by_group": label_rates_by_group,
            "class_imbalance": class_imbalance,
        },
        # chart-ready aggregates
        "charts": {
            "distributions": distributions,
            "label_rates_by_group": label_rates_by_group,
        },
    }

    save_report_json(report_id=report_id, data=result)
    return result


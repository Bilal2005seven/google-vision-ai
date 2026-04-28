from __future__ import annotations

import math
import uuid
from typing import Any

import pandas as pd
from fairlearn.metrics import demographic_parity_difference, equal_opportunity_difference, equalized_odds_difference
from aif360.datasets import StandardDataset
from aif360.metrics import ClassificationMetric

from app.services.reporting.filesystem_store import save_report_json


def _is_nan(x: Any) -> bool:
    try:
        return math.isnan(float(x))
    except Exception:
        return False


def _make_positive_mask(series: pd.Series, positive_label: float | None) -> pd.Series:
    if positive_label is not None:
        return pd.to_numeric(series, errors="coerce") == positive_label

    # Infer from binary encodings if possible
    unique = set(series.dropna().unique().tolist())
    if unique.issubset({0, 1}) or unique.issubset({0.0, 1.0}):
        return pd.to_numeric(series, errors="coerce") == 1

    lowered = series.astype(str).str.lower()
    return lowered.isin({"1", "true", "yes", "y", "positive", "pos"})


def _compute_confusion(y_true: pd.Series, y_pred: pd.Series) -> dict[str, int]:
    # Expect y_true/y_pred as {0,1}
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


def evaluate_model_fairness(payload: dict[str, Any]) -> dict[str, Any]:
    file_path = payload.get("file_path")
    sensitive_attributes: list[str] = payload.get("sensitive_attributes") or []
    y_true_column: str = payload.get("y_true_column")
    y_pred_column: str | None = payload.get("y_pred_column")
    positive_label_raw = payload.get("positive_label")

    if not file_path:
        raise ValueError("file_path is required")
    if not sensitive_attributes:
        raise ValueError("sensitive_attributes is required")
    if not y_true_column:
        raise ValueError("y_true_column is required")

    if positive_label_raw is not None and _is_nan(positive_label_raw):
        positive_label_raw = None
    positive_label = float(positive_label_raw) if positive_label_raw is not None else None

    df = pd.read_csv(file_path)

    if y_pred_column is None or y_pred_column == "":
        for cand in ["y_pred", "y_pred_label", "yhat", "pred", "prediction"]:
            if cand in df.columns:
                y_pred_column = cand
                break
    if not y_pred_column or y_pred_column not in df.columns:
        raise ValueError("y_pred_column is required (or provide a column named y_pred/prediction).")

    if y_true_column not in df.columns:
        raise ValueError(f"Missing y_true_column: {y_true_column}")

    # Convert ground truth and predictions to 0/1.
    y_true_mask = _make_positive_mask(df[y_true_column], positive_label)
    y_pred_mask = _make_positive_mask(df[y_pred_column], positive_label)

    y_true_bin = y_true_mask.astype(int)
    y_pred_bin = y_pred_mask.astype(int)

    sensitive_df = df[sensitive_attributes]

    # Fairlearn: group fairness metrics
    dp_diff = demographic_parity_difference(
        y_true_bin,
        y_pred_bin,
        sensitive_features=sensitive_df,
    )
    eo_diff = equal_opportunity_difference(
        y_true_bin,
        y_pred_bin,
        sensitive_features=sensitive_df,
    )
    eodds_diff = equalized_odds_difference(
        y_true_bin,
        y_pred_bin,
        sensitive_features=sensitive_df,
    )

    metrics: dict[str, Any] = {
        "demographic_parity_difference": float(dp_diff),
        "equal_opportunity_difference": float(eo_diff),
        "equalized_odds_difference": float(eodds_diff),
    }

    # Confusion-matrix breakdown by sensitive-group (supports multiple attributes)
    group_confusion: list[dict[str, Any]] = []
    grouped = df.groupby(sensitive_attributes, dropna=False)
    for keys, sub in grouped:
        if len(sensitive_attributes) == 1:
            keys = (keys,)
        key_parts = [f"{attr}={sub_val}" for attr, sub_val in zip(sensitive_attributes, keys)]
        label = "|".join(key_parts)

        ytg = y_true_bin.loc[sub.index]
        ypg = y_pred_bin.loc[sub.index]
        cm = _compute_confusion(ytg, ypg)
        group_confusion.append(
            {
                "group": label,
                "n": int(len(sub)),
                **cm,
                "positive_rate": float(ytg.mean()) if len(sub) else 0.0,
            }
        )

    # AIF360: compute disparate impact / avg odds / equal opportunity.
    # MVP limitation: AIF360 configuration is ambiguous for multi-attribute groups; we do it only for 1 attribute.
    if len(sensitive_attributes) == 1:
        attr = sensitive_attributes[0]
        protected_series = df[attr]
        priv_val = protected_series.mode(dropna=True)
        if priv_val.empty:
            priv_val = pd.Series([0]).iloc[0]
        else:
            priv_val = priv_val.iloc[0]

        # Build aligned AIF360 datasets with identical feature schema.
        df_true = pd.DataFrame(
            {
                "label": y_true_bin.astype(float).values,
                attr: protected_series.values,
            }
        )
        df_pred = pd.DataFrame(
            {
                "label": y_pred_bin.astype(float).values,
                attr: protected_series.values,
            }
        )

        favorable_value = 1.0

        # Privileged/unprivileged mapping is inferred by StandardDataset using privileged_classes.
        dataset = StandardDataset(
            df=df_true,
            label_name="label",
            favorable_classes=[favorable_value],
            protected_attribute_names=[attr],
            privileged_classes=[[priv_val]],
        )
        classified_dataset = StandardDataset(
            df=df_pred,
            label_name="label",
            favorable_classes=[favorable_value],
            protected_attribute_names=[attr],
            privileged_classes=[[priv_val]],
        )

        # After StandardDataset encoding, privileged/unprivileged are mapped to {1,0}.
        metric = ClassificationMetric(
            dataset,
            classified_dataset,
            unprivileged_groups=[{attr: 0}],
            privileged_groups=[{attr: 1}],
        )

        metrics.update(
            {
                "disparate_impact": float(metric.disparate_impact()),
                "average_odds_difference": float(metric.average_odds_difference()),
                "equal_opportunity_difference_aif360": float(metric.equal_opportunity_difference()),
            }
        )
        metrics["aif360_note"] = "Computed using privileged=most_frequent value."
    else:
        metrics["aif360_note"] = "AIF360 MVP computes only when a single sensitive attribute is provided."

    report_id = str(uuid.uuid4())
    result: dict[str, Any] = {
        "status": "completed",
        "report_id": report_id,
        "summary": {
            "n_rows": int(len(df)),
            "y_true_column": y_true_column,
            "y_pred_column": y_pred_column,
            "positive_label": positive_label,
        },
        "metrics": metrics,
        "group_confusion": group_confusion,
        "charts": {
            "group_confusion": group_confusion,
        },
    }

    save_report_json(report_id=report_id, data=result)
    return result


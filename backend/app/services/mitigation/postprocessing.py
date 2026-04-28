from __future__ import annotations

import math
import uuid
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator
from fairlearn.metrics import demographic_parity_difference, equal_opportunity_difference, equalized_odds_difference
from fairlearn.postprocessing import ThresholdOptimizer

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

    unique = set(series.dropna().unique().tolist())
    if unique.issubset({0, 1}) or unique.issubset({0.0, 1.0}):
        return pd.to_numeric(series, errors="coerce") == 1

    lowered = series.astype(str).str.lower()
    return lowered.isin({"1", "true", "yes", "y", "positive", "pos"})


def _compute_confusion(y_true: pd.Series, y_pred: pd.Series) -> dict[str, int]:
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


@dataclass
class ScoreEstimator(BaseEstimator):
    """
    Minimal estimator wrapper so Fairlearn can take already-computed scores.

    ThresholdOptimizer will call:
    - estimator.fit(X, y)  (we no-op)
    - estimator.predict_proba(X)  (we return [1-score, score])
    """

    def fit(self, X: Any, y: Any = None, **kwargs: Any) -> "ScoreEstimator":
        return self

    def predict_proba(self, X: Any) -> np.ndarray:
        # X is expected to have the score as the first (and only) column.
        if isinstance(X, pd.DataFrame):
            score = X.iloc[:, 0].to_numpy(dtype=float)
        elif isinstance(X, pd.Series):
            score = X.to_numpy(dtype=float)
        else:
            score = np.asarray(X, dtype=float).reshape(-1)

        score = np.nan_to_num(score, nan=0.0, posinf=1.0, neginf=0.0)
        score = np.clip(score, 0.0, 1.0)
        return np.vstack([1.0 - score, score]).T


def _compute_aif360_single_attr(df: pd.DataFrame, *, attr: str, y_true_bin: pd.Series, y_pred_bin: pd.Series) -> dict[str, float]:
    protected_series = df[attr]
    priv_mode = protected_series.mode(dropna=True)
    if priv_mode.empty:
        priv_val = 0
    else:
        priv_val = priv_mode.iloc[0]

    df_true = pd.DataFrame({"label": y_true_bin.astype(float).values, attr: protected_series.values})
    df_pred = pd.DataFrame({"label": y_pred_bin.astype(float).values, attr: protected_series.values})

    dataset = StandardDataset(
        df=df_true,
        label_name="label",
        favorable_classes=[1.0],
        protected_attribute_names=[attr],
        privileged_classes=[[priv_val]],
    )
    classified_dataset = StandardDataset(
        df=df_pred,
        label_name="label",
        favorable_classes=[1.0],
        protected_attribute_names=[attr],
        privileged_classes=[[priv_val]],
    )

    metric = ClassificationMetric(
        dataset,
        classified_dataset,
        unprivileged_groups=[{attr: 0}],
        privileged_groups=[{attr: 1}],
    )
    return {
        "disparate_impact": float(metric.disparate_impact()),
        "average_odds_difference": float(metric.average_odds_difference()),
        "equal_opportunity_difference_aif360": float(metric.equal_opportunity_difference()),
    }


def _fairlearn_metrics(y_true_bin: pd.Series, y_pred_bin: pd.Series, sensitive_df: pd.DataFrame) -> dict[str, float]:
    return {
        "demographic_parity_difference": float(
            demographic_parity_difference(y_true_bin, y_pred_bin, sensitive_features=sensitive_df)
        ),
        "equal_opportunity_difference": float(
            equal_opportunity_difference(y_true_bin, y_pred_bin, sensitive_features=sensitive_df)
        ),
        "equalized_odds_difference": float(
            equalized_odds_difference(y_true_bin, y_pred_bin, sensitive_features=sensitive_df)
        ),
    }


def postprocess_threshold(payload: dict[str, Any]) -> dict[str, Any]:
    file_path = payload.get("file_path")
    sensitive_attributes: list[str] = payload.get("sensitive_attributes") or []
    y_true_column: str = payload.get("y_true_column")
    y_score_column: str = payload.get("y_score_column")
    constraints_raw: str = payload.get("constraints") or "equalized_odds"
    positive_label_raw = payload.get("positive_label")

    if not file_path:
        raise ValueError("file_path is required")
    if not sensitive_attributes:
        raise ValueError("sensitive_attributes is required")
    if not y_true_column:
        raise ValueError("y_true_column is required")
    if not y_score_column:
        raise ValueError("y_score_column is required")

    if positive_label_raw is not None and _is_nan(positive_label_raw):
        positive_label_raw = None
    positive_label = float(positive_label_raw) if positive_label_raw is not None else None

    df = pd.read_csv(file_path)
    if y_true_column not in df.columns:
        raise ValueError(f"Missing y_true_column: {y_true_column}")
    if y_score_column not in df.columns:
        raise ValueError(f"Missing y_score_column: {y_score_column}")
    for col in sensitive_attributes:
        if col not in df.columns:
            raise ValueError(f"Missing sensitive attribute column: {col}")

    sensitive_df = df[sensitive_attributes]

    y_true_mask = _make_positive_mask(df[y_true_column], positive_label)
    y_true_bin = y_true_mask.astype(int)

    # Baseline hard predictions from scores at 0.5 threshold.
    scores = pd.to_numeric(df[y_score_column], errors="coerce")
    scores = scores.fillna(0.0).clip(0.0, 1.0)
    y_pred_before = (scores >= 0.5).astype(int)

    before_metrics = _fairlearn_metrics(y_true_bin, y_pred_before, sensitive_df)

    before_group_confusion: list[dict[str, Any]] = []
    grouped = df.groupby(sensitive_attributes, dropna=False)
    for keys, sub in grouped:
        if len(sensitive_attributes) == 1:
            keys = (keys,)
        label = "|".join([f"{attr}={val}" for attr, val in zip(sensitive_attributes, keys)])
        cm = _compute_confusion(y_true_bin.loc[sub.index], y_pred_before.loc[sub.index])
        before_group_confusion.append({"group": label, "n": int(len(sub)), **cm})

    # Map our domain constraint names to Fairlearn constraints.
    constraint_map = {
        "demographic_parity": "demographic_parity",
        "equal_opportunity": "true_positive_rate_parity",
        "equalized_odds": "equalized_odds",
    }
    constraints = constraint_map.get(constraints_raw, constraints_raw)

    objective = "balanced_accuracy_score"

    # ThresholdOptimizer expects an estimator that can produce soft predictions.
    X = df[[y_score_column]].rename(columns={y_score_column: "score"})
    optimizer = ThresholdOptimizer(
        estimator=ScoreEstimator(),
        constraints=constraints,
        objective=objective,
        grid_size=200,
        prefit=False,
        predict_method="predict_proba",
    )

    optimizer.fit(X, y_true_bin, sensitive_features=sensitive_df)
    y_pred_after = optimizer.predict(X, sensitive_features=sensitive_df)

    y_pred_after_series = pd.Series(y_pred_after, index=df.index)

    after_metrics = _fairlearn_metrics(y_true_bin, y_pred_after_series, sensitive_df)

    after_group_confusion: list[dict[str, Any]] = []
    for keys, sub in grouped:
        if len(sensitive_attributes) == 1:
            keys = (keys,)
        label = "|".join([f"{attr}={val}" for attr, val in zip(sensitive_attributes, keys)])
        cm = _compute_confusion(y_true_bin.loc[sub.index], y_pred_after_series.loc[sub.index])
        after_group_confusion.append({"group": label, "n": int(len(sub)), **cm})

    result_metrics: dict[str, Any] = {
        "before": before_metrics,
        "after": after_metrics,
    }

    if len(sensitive_attributes) == 1:
        attr = sensitive_attributes[0]
        result_metrics["aif360_before"] = _compute_aif360_single_attr(
            df, attr=attr, y_true_bin=y_true_bin, y_pred_bin=y_pred_before
        )
        result_metrics["aif360_after"] = _compute_aif360_single_attr(
            df, attr=attr, y_true_bin=y_true_bin, y_pred_bin=y_pred_after_series
        )

    report_id = str(uuid.uuid4())
    result: dict[str, Any] = {
        "status": "completed",
        "report_id": report_id,
        "summary": {
            "constraint": constraints,
            "objective": objective,
        },
        "before": {"metrics": before_metrics, "group_confusion": before_group_confusion},
        "after": {"metrics": after_metrics, "group_confusion": after_group_confusion},
        "result_metrics": result_metrics,
    }

    save_report_json(report_id=report_id, data=result)
    return result


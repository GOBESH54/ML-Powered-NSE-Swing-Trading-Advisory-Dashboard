from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBClassifier


FEATURE_COLUMNS = [
    "pullback_depth_atr",
    "days_since_breakout",
    "rsi_slope",
    "macd_hist_slope",
    "volatility_contraction_score",
    "relative_strength",
    "sector_momentum_score",
    "news_sentiment_score",
]


@dataclass
class ModelBundle:
    model: XGBClassifier
    cv_scores: List[float]


def _build_model(scale_pos_weight: float, use_gpu: bool) -> XGBClassifier:
    params = {
        "n_estimators": 240,
        "max_depth": 4,
        "learning_rate": 0.05,
        "subsample": 0.85,
        "colsample_bytree": 0.85,
        "objective": "binary:logistic",
        "eval_metric": "logloss",
        "scale_pos_weight": max(scale_pos_weight, 1.0),
        "random_state": 42,
        "n_jobs": -1,
        "tree_method": "hist",
    }
    if use_gpu:
        params["device"] = "cuda"
    return XGBClassifier(**params)


def train_walk_forward(df: pd.DataFrame, n_splits: int = 5, use_gpu: bool = False) -> ModelBundle:
    data = df.copy()
    data = data.replace([np.inf, -np.inf], np.nan)
    data = data.dropna(subset=FEATURE_COLUMNS + ["target"]).sort_values("date").reset_index(drop=True)
    if len(data) < 400:
        raise ValueError("Insufficient samples for robust walk-forward training.")

    X = data[FEATURE_COLUMNS].values
    y = data["target"].astype(int).values

    tscv = TimeSeriesSplit(n_splits=n_splits)
    scores: List[float] = []
    effective_use_gpu = use_gpu

    for train_idx, test_idx in tscv.split(X):
        X_train, X_test = X[train_idx], X[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]
        ratio = (y_train == 0).sum() / max((y_train == 1).sum(), 1)

        model = _build_model(ratio, use_gpu=effective_use_gpu)
        try:
            model.fit(X_train, y_train, verbose=False)
        except Exception:
            if not effective_use_gpu:
                raise
            effective_use_gpu = False
            model = _build_model(ratio, use_gpu=False)
            model.fit(X_train, y_train, verbose=False)
        proba = model.predict_proba(X_test)[:, 1]
        brier = np.mean((proba - y_test) ** 2)
        scores.append(float(1.0 - brier))

    final_ratio = (y == 0).sum() / max((y == 1).sum(), 1)
    final_model = _build_model(final_ratio, use_gpu=effective_use_gpu)
    final_model.fit(X, y, verbose=False)
    return ModelBundle(model=final_model, cv_scores=scores)


def predict_probability(model: XGBClassifier, features: pd.Series) -> float:
    x = features[FEATURE_COLUMNS].to_frame().T.fillna(0.0)
    return float(model.predict_proba(x.values)[:, 1][0])

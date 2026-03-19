from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd


@dataclass
class SetupContext:
    breakout_idx: int
    pullback_idx: int
    confirmation_idx: int
    breakout_level: float
    pullback_depth_atr: float
    days_since_breakout: int
    confirmation_strength: float
    trend_strength: float


def detect_setup(df: pd.DataFrame) -> Optional[SetupContext]:
    if len(df) < 220:
        return None

    x = df.copy().reset_index(drop=True)
    x["breakout_cond"] = (
        (x["close"] > x["high_50"].shift(1))
        & (x["ema20"] > x["ema50"])
        & (x["close"] > x["sma200"])
        & (x["volume"] > 1.5 * x["vol_ma20"])
        & (x["rsi"] > 55)
    )

    start = max(0, len(x) - 10)
    breakout_rows = x.index[(x.index >= start) & (x["breakout_cond"])].tolist()
    if not breakout_rows:
        return None

    breakout_idx = breakout_rows[-1]
    breakout_level = float(x.loc[breakout_idx, "high_50"])

    post = x.iloc[breakout_idx + 1 :].copy()
    if post.empty:
        return None

    if (post["close"] < breakout_level).any():
        return None

    post["peak_since_breakout"] = post["high"].cummax()
    post["pullback_depth_atr"] = (post["peak_since_breakout"] - post["low"]) / post["atr"].replace(0, np.nan)

    pullback_candidates = post.index[
        (post["pullback_depth_atr"].between(0.8, 1.5))
        & (post["rsi"].between(45, 55))
        & (post["volume"] < post["vol_ma20"])
        & (post["low"] >= post[["ema20", "ema50"]].min(axis=1) * 0.995)
    ].tolist()

    if not pullback_candidates:
        return None
    pullback_idx = pullback_candidates[0]

    confirmation_idx = len(x) - 1
    if confirmation_idx <= pullback_idx or confirmation_idx < 2:
        return None

    prev_high = float(x.loc[confirmation_idx - 1, "high"])
    pullback_high_window = x.loc[max(pullback_idx - 5, breakout_idx):pullback_idx, "high"]
    pullback_high = float(pullback_high_window.max())

    row = x.loc[confirmation_idx]
    candle_range = max(row["high"] - row["low"], 1e-6)
    body = row["close"] - row["open"]
    body_ratio = body / candle_range

    bullish = row["close"] > row["open"]
    strong_body = body_ratio > 0.5
    close_above_prev_high = row["close"] > prev_high
    volume_expansion = row["volume"] > 1.2 * row["vol_ma20"]
    above_pullback_high = row["close"] > pullback_high

    if not (bullish and strong_body and close_above_prev_high and volume_expansion and above_pullback_high):
        return None

    vol_ratio = float(row["volume"] / max(row["vol_ma20"], 1.0))
    confirmation_strength = float(np.clip((body_ratio + min(vol_ratio / 2.0, 1.0)) / 2.0, 0.0, 1.0))

    trend_strength = float(np.clip(
        0.25 * (1.0 if row["ema20"] > row["ema50"] else 0.0)
        + 0.25 * (1.0 if row["close"] > row["sma200"] else 0.0)
        + 0.25 * np.clip(row.get("relative_strength", 0.0) + 0.5, 0.0, 1.0)
        + 0.25 * np.clip((row["rsi"] - 50.0) / 20.0, 0.0, 1.0),
        0.0,
        1.0,
    ))

    return SetupContext(
        breakout_idx=breakout_idx,
        pullback_idx=pullback_idx,
        confirmation_idx=confirmation_idx,
        breakout_level=breakout_level,
        pullback_depth_atr=float(row["pullback_depth_atr"]),
        days_since_breakout=int(confirmation_idx - breakout_idx),
        confirmation_strength=confirmation_strength,
        trend_strength=trend_strength,
    )


def build_explanation(symbol: str, row: pd.Series, setup: SetupContext, probability: float, regime: str, rr: float) -> str:
    return (
        f"{symbol}: Fresh breakout {setup.days_since_breakout} days ago above 50-day high. "
        f"Pullback of {setup.pullback_depth_atr:.2f} ATR into EMA zone with contracting volume. "
        f"RSI now at {row['rsi']:.1f} with improving momentum. "
        f"Confirmation candle closed above prior high with {row['volume']/max(row['vol_ma20'],1):.2f}x volume. "
        f"Probability: {probability:.2f}. Risk-Reward: 1:{rr:.2f}. Market Regime: {regime}."
    )

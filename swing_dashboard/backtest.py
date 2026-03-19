from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np
import pandas as pd


@dataclass
class BacktestResult:
    cagr: float
    max_drawdown: float
    sharpe: float
    win_rate: float
    expectancy_r: float
    equity_curve: List[float]


def run_portfolio_rotation_backtest(
    signals_df: pd.DataFrame,
    start_capital: float,
    risk_per_trade: float,
    top_n: int = 10,
) -> BacktestResult:
    if signals_df.empty:
        return BacktestResult(0.0, 0.0, 0.0, 0.0, 0.0, [start_capital])

    signals_df = signals_df.sort_values(["date", "rank_score"], ascending=[True, False]).copy()
    cutoff = signals_df["date"].max() - pd.Timedelta(days=365)
    signals_df = signals_df[signals_df["date"] >= cutoff]

    equity = start_capital
    equity_curve = [equity]
    r_values: List[float] = []

    for _, grp in signals_df.groupby("date"):
        day = grp.head(top_n)
        if day.empty:
            continue
        risk_budget = equity * risk_per_trade
        risk_per_position = risk_budget / len(day)

        day_r = 0.0
        for _, row in day.iterrows():
            atr = max(float(row["atr"]), 1e-6)
            entry = float(row["close"])
            stop = entry - atr
            target = entry + 1.5 * atr

            hit_stop = float(row["future_min_low"]) <= stop
            hit_target = float(row["future_max_high"]) >= target

            if hit_stop and hit_target:
                r = -1.0
            elif hit_target:
                r = 1.5
            elif hit_stop:
                r = -1.0
            else:
                r = (float(row["future_exit_close"]) - entry) / atr

            day_r += r
            r_values.append(r)

        equity += risk_per_position * day_r
        equity_curve.append(equity)

    if len(equity_curve) < 2:
        return BacktestResult(0.0, 0.0, 0.0, 0.0, 0.0, equity_curve)

    eq = pd.Series(equity_curve)
    ret = eq.pct_change().dropna()
    years = max(len(ret) / 252.0, 1e-6)
    cagr = ((eq.iloc[-1] / eq.iloc[0]) ** (1 / years) - 1) * 100

    running_max = eq.cummax()
    dd = ((eq - running_max) / running_max).min() * 100
    sharpe = float((ret.mean() / ret.std()) * np.sqrt(252)) if ret.std() > 0 else 0.0

    wins = [r for r in r_values if r > 0]
    win_rate = (len(wins) / len(r_values) * 100) if r_values else 0.0
    expectancy = float(np.mean(r_values)) if r_values else 0.0

    return BacktestResult(float(cagr), abs(float(dd)), sharpe, win_rate, expectancy, equity_curve)

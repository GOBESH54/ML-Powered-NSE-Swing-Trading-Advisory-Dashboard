from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def save_stock_chart(out_path: Path, symbol: str, df: pd.DataFrame, breakout_idx: int, pullback_idx: int, confirmation_idx: int) -> None:
    x = df.tail(120).reset_index(drop=True)
    base = len(df) - len(x)

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(x["date"], x["close"], label="Close", linewidth=1.4)
    ax.plot(x["date"], x["ema20"], label="EMA20", linewidth=1.0)
    ax.plot(x["date"], x["ema50"], label="EMA50", linewidth=1.0)
    ax.plot(x["date"], x["sma200"], label="SMA200", linewidth=1.0)

    if breakout_idx >= base:
        ax.scatter(x.loc[breakout_idx - base, "date"], x.loc[breakout_idx - base, "close"], marker="^", s=80, label="Breakout")
    if pullback_idx >= base:
        ax.scatter(x.loc[pullback_idx - base, "date"], x.loc[pullback_idx - base, "close"], marker="o", s=80, label="Pullback")
    if confirmation_idx >= base:
        ax.scatter(x.loc[confirmation_idx - base, "date"], x.loc[confirmation_idx - base, "close"], marker="*", s=120, label="Confirmation")

    atr = x["atr"].iloc[-1]
    ax.plot(x["date"], x["close"] + atr, linestyle="--", linewidth=0.8, label="+1 ATR")
    ax.plot(x["date"], x["close"] - atr, linestyle="--", linewidth=0.8, label="-1 ATR")

    ax.set_title(f"{symbol} - 120D Swing Structure")
    ax.legend(loc="best")
    ax.grid(alpha=0.2)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out_path, dpi=130)
    plt.close(fig)


def save_sector_heatmap(out_path: Path, sector_scores: pd.DataFrame) -> None:
    if sector_scores.empty:
        return
    data = sector_scores.pivot_table(index="sector", values="probability", aggfunc="mean")
    fig, ax = plt.subplots(figsize=(8, max(4, len(data) * 0.35)))
    sns.heatmap(data, annot=True, fmt=".2f", cmap="RdYlGn", ax=ax)
    ax.set_title("Sector Probability Heatmap")
    fig.tight_layout()
    fig.savefig(out_path, dpi=130)
    plt.close(fig)


def save_correlation_heatmap(out_path: Path, returns_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Tuple[str, str, float]]]:
    corr = returns_df.corr()
    fig, ax = plt.subplots(figsize=(8, 7))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax)
    ax.set_title("60-Day Return Correlation (Top 10)")
    fig.tight_layout()
    fig.savefig(out_path, dpi=130)
    plt.close(fig)

    warnings: List[Tuple[str, str, float]] = []
    cols = list(corr.columns)
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            v = float(corr.iloc[i, j])
            if v > 0.75:
                warnings.append((cols[i], cols[j], v))
    return corr, warnings


def save_equity_curve(out_path: Path, equity: List[float]) -> None:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(equity, linewidth=1.4)
    ax.set_title("Backtest Equity Curve (1Y Portfolio Rotation)")
    ax.set_xlabel("Trade Events")
    ax.set_ylabel("Equity")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_path, dpi=130)
    plt.close(fig)


def write_report(path: Path, payload: Dict) -> None:
    lines: List[str] = []
    lines.append("# Swing Trading Advisory Dashboard")
    lines.append("")
    lines.append(f"- Market Regime: **{payload['market_regime']}**")
    lines.append(f"- Date: **{payload['run_date']}**")
    lines.append("")

    summary = payload.get("scan_summary")
    if summary:
        lines.append("## Scan Summary")
        lines.append(
            f"- Universe: {summary['total_universe']} | History Loaded: {summary['history_loaded']} | "
            f"Liquid Pass: {summary['liquid_pass']} | Setup Detected: {summary['setup_detected']} | "
            f"ATR Pass: {summary['atr_pass']} | Final Candidates: {summary['final_candidates']}"
        )
        lines.append("")

    if payload.get("message"):
        lines.append(payload["message"])
        path.write_text("\n".join(lines), encoding="utf-8")
        return

    lines.append("## Top 10 Candidates")
    lines.append("")
    for row in payload["candidates"]:
        lines.append(
            f"- {row['symbol']}: prob={row['probability']:.2f}, rank_score={row['rank_score']:.3f}, "
            f"entry={row['entry_price']:.2f}, stop={row['stop_loss']:.2f}, target={row['target_low']:.2f}-{row['target_high']:.2f}"
        )
        lines.append(f"  - {row['explanation']}")

    lines.append("")
    lines.append("## Correlation Warnings")
    if payload.get("correlation_warnings"):
        for a, b, c in payload["correlation_warnings"]:
            lines.append(f"- High correlation: {a} vs {b} = {c:.2f}. Consider diversification.")
    else:
        lines.append("- No pair above 0.75 correlation.")

    lines.append("")
    lines.append("## Backtest (Last 1 Year)")
    bt = payload["backtest"]
    lines.append(f"- CAGR: {bt['cagr']:.2f}%")
    lines.append(f"- Max Drawdown: {bt['max_drawdown']:.2f}%")
    lines.append(f"- Sharpe: {bt['sharpe']:.2f}")
    lines.append(f"- Win Rate: {bt['win_rate']:.2f}%")
    lines.append(f"- Expectancy (R): {bt['expectancy_r']:.2f}")

    lines.append("")
    lines.append("## Policy")
    lines.append("- Advisory only. No auto-order placement.")
    path.write_text("\n".join(lines), encoding="utf-8")

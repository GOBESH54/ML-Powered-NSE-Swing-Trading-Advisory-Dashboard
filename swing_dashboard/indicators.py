from __future__ import annotations

import numpy as np
import pandas as pd


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    x = df.copy()
    x["ema20"] = x["close"].ewm(span=20, adjust=False).mean()
    x["ema50"] = x["close"].ewm(span=50, adjust=False).mean()
    x["sma200"] = x["close"].rolling(200).mean()

    delta = x["close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    x["rsi"] = 100 - (100 / (1 + rs))

    ema12 = x["close"].ewm(span=12, adjust=False).mean()
    ema26 = x["close"].ewm(span=26, adjust=False).mean()
    x["macd"] = ema12 - ema26
    x["macd_signal"] = x["macd"].ewm(span=9, adjust=False).mean()
    x["macd_hist"] = x["macd"] - x["macd_signal"]

    tr = pd.concat([
        x["high"] - x["low"],
        (x["high"] - x["close"].shift(1)).abs(),
        (x["low"] - x["close"].shift(1)).abs(),
    ], axis=1).max(axis=1)
    x["atr"] = tr.rolling(14).mean()

    x["vol_ma20"] = x["volume"].rolling(20).mean()
    x["high_50"] = x["high"].rolling(50).max()
    x["turnover"] = x["close"] * x["volume"]
    x["turnover_ma20"] = x["turnover"].rolling(20).mean()

    x["rsi_slope"] = x["rsi"].diff(3) / 3.0
    x["macd_hist_slope"] = x["macd_hist"].diff(3) / 3.0
    x["atr_ma20"] = x["atr"].rolling(20).mean()
    x["volatility_contraction_score"] = (x["atr_ma20"] / x["atr"].replace(0, np.nan)).clip(0, 3)

    x["ret_20"] = x["close"].pct_change(20)
    return x


def add_relative_strength(df: pd.DataFrame, nifty_df: pd.DataFrame) -> pd.DataFrame:
    n = nifty_df[["date", "close"]].rename(columns={"close": "nifty_close"})
    merged = df.merge(n, on="date", how="left")
    merged["nifty_ret_20"] = merged["nifty_close"].pct_change(20, fill_method=None)
    merged["relative_strength"] = merged["ret_20"] - merged["nifty_ret_20"]
    return merged


def add_target(df: pd.DataFrame, days: int = 5, atr_mult: float = 1.5) -> pd.DataFrame:
    x = df.copy()
    x["future_max_high"] = x["high"].shift(-1).rolling(days).max()
    x["future_min_low"] = x["low"].shift(-1).rolling(days).min()
    x["future_exit_close"] = x["close"].shift(-days)
    x["target"] = ((x["future_max_high"] - x["close"]) >= atr_mult * x["atr"]).astype(int)
    return x

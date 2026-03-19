from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from typing import Dict, List

import numpy as np
import pandas as pd

from swing_dashboard.backtest import run_portfolio_rotation_backtest
from swing_dashboard.config import Settings
from swing_dashboard.data_clients import NewsSentimentClient, UpstoxDataClient
from swing_dashboard.indicators import add_indicators, add_relative_strength, add_target
from swing_dashboard.modeling import FEATURE_COLUMNS, predict_probability, train_walk_forward
from swing_dashboard.reporting import (
    save_correlation_heatmap,
    save_equity_curve,
    save_sector_heatmap,
    save_stock_chart,
    write_report,
)
from swing_dashboard.signals import build_explanation, detect_setup


def _position_size(capital: float, risk_per_trade: float, entry: float, stop: float) -> int:
    risk_rupees = capital * risk_per_trade
    per_share = max(entry - stop, 1e-6)
    return int(risk_rupees // per_share)


def run_daily_dashboard(settings: Settings) -> Dict:
    run_date = datetime.now().strftime("%Y-%m-%d")
    out_dir = settings.output_dir / run_date.replace("-", "")
    out_dir.mkdir(parents=True, exist_ok=True)

    client = UpstoxDataClient(
        settings.upstox_access_token,
        timeout_seconds=settings.api_timeout_seconds,
    )
    news_client = NewsSentimentClient(settings.news_api_key)

    end = datetime.now()
    start = end - timedelta(days=settings.history_days + 120)

    print("[1/6] Checking market regime...", flush=True)
    nifty = client.get_daily_ohlcv("NSE_INDEX|Nifty 50", start, end)
    if nifty.empty:
        raise RuntimeError("Unable to fetch NIFTY50 data from Upstox.")
    nifty = add_indicators(nifty)
    last_nifty = nifty.dropna(subset=["sma200"]).iloc[-1]
    bullish = bool(last_nifty["close"] > last_nifty["sma200"])

    payload: Dict = {"run_date": run_date, "market_regime": "Bullish" if bullish else "Not Bullish"}
    if not bullish:
        payload["message"] = "Market not in bullish regime. No new swing setups today."
        write_report(out_dir / "report.md", payload)
        return payload

    print("[2/6] Loading NSE universe...", flush=True)
    inst = client.get_instruments()
    universe = inst[inst["instrument_key"].astype(str).str.startswith("NSE_EQ|")].copy()
    universe = universe.drop_duplicates(subset=["trading_symbol"]).reset_index(drop=True)
    if settings.universe_limit > 0:
        universe = universe.head(settings.universe_limit)

    total_universe = len(universe)
    fetched_history = 0
    liquid_pass = 0

    symbol_frames: Dict[str, pd.DataFrame] = {}
    meta_rows: List[Dict] = []
    universe_rows = [r for _, r in universe.iterrows()]

    def _fetch_row(r: pd.Series):
        symbol = str(r["trading_symbol"]).upper()
        key = str(r["instrument_key"])
        try:
            df = client.get_daily_ohlcv(key, start, end)
        except Exception:
            return None
        if len(df) < 260:
            return None

        df = add_indicators(df)
        df = add_relative_strength(df, nifty)
        df = add_target(df, days=settings.target_days, atr_mult=settings.target_atr_mult)
        df["symbol"] = symbol

        last = df.iloc[-1]
        if pd.isna(last["close"]) or pd.isna(last["turnover_ma20"]):
            return (symbol, df, False, str(r.get("name", symbol)))
        if float(last["close"]) <= settings.min_price:
            return (symbol, df, False, str(r.get("name", symbol)))
        if float(last["turnover_ma20"]) <= settings.min_turnover:
            return (symbol, df, False, str(r.get("name", symbol)))
        return (symbol, df, True, str(r.get("name", symbol)))

    print(
        f"[3/6] Fetching OHLCV for {total_universe} symbols (workers={settings.fetch_workers})...",
        flush=True,
    )
    processed = 0
    with ThreadPoolExecutor(max_workers=max(1, settings.fetch_workers)) as executor:
        futures = [executor.submit(_fetch_row, r) for r in universe_rows]
        for future in as_completed(futures):
            processed += 1
            if processed % 50 == 0 or processed == total_universe:
                print(f"  progress: {processed}/{total_universe}", flush=True)
            out = future.result()
            if out is None:
                continue
            symbol, df, is_liquid, name = out
            fetched_history += 1
            symbol_frames[symbol] = df
            if is_liquid:
                liquid_pass += 1
                meta_rows.append({"symbol": symbol, "name": name})

    if not meta_rows:
        payload["scan_summary"] = {
            "total_universe": total_universe,
            "history_loaded": fetched_history,
            "liquid_pass": liquid_pass,
            "setup_detected": 0,
            "atr_pass": 0,
            "final_candidates": 0,
        }
        payload["message"] = "No liquid NSE stocks passed the universe filter today."
        write_report(out_dir / "report.md", payload)
        return payload

    liquid = pd.DataFrame(meta_rows).drop_duplicates(subset=["symbol"])
    liquid["sector"] = liquid["name"].str.split().str[0].fillna("UNKNOWN")

    print("[4/6] Detecting setups and engineering features...", flush=True)
    sector_ret_rows: List[Dict] = []
    for _, row in liquid.iterrows():
        sdf = symbol_frames[row["symbol"]]
        ret20 = float(sdf["ret_20"].iloc[-1]) if not pd.isna(sdf["ret_20"].iloc[-1]) else 0.0
        sector_ret_rows.append({"sector": row["sector"], "ret20": ret20})
    sector_score = pd.DataFrame(sector_ret_rows).groupby("sector", as_index=False)["ret20"].mean()
    sector_score = sector_score.rename(columns={"ret20": "sector_momentum_score"})
    liquid = liquid.merge(sector_score, on="sector", how="left")

    candidates: List[Dict] = []
    training_rows: List[pd.DataFrame] = []
    setup_detected = 0
    atr_pass = 0

    for _, row in liquid.iterrows():
        symbol = row["symbol"]
        df = symbol_frames[symbol].copy()
        df["sector_momentum_score"] = float(row["sector_momentum_score"])
        df["news_sentiment_score"] = 0.0

        hist = df.copy()
        hist["pullback_depth_atr"] = ((hist["high"].rolling(15).max() - hist["low"]) / hist["atr"]).clip(0, 5)
        hist["days_since_breakout"] = (hist["close"] > hist["high_50"].shift(1)).astype(int)
        hist["days_since_breakout"] = hist["days_since_breakout"].groupby((hist["days_since_breakout"] == 0).cumsum()).cumsum()
        training_rows.append(hist[["date", "symbol", "close", "atr", "future_max_high", "future_min_low", "future_exit_close", "target"] + FEATURE_COLUMNS])

        setup = detect_setup(df)
        if setup is None:
            continue
        setup_detected += 1

        last = df.iloc[-1]
        atr_ratio = float(last["atr"] / last["close"]) if last["close"] else np.nan
        if pd.isna(atr_ratio) or atr_ratio < settings.atr_ratio_min or atr_ratio > settings.atr_ratio_max:
            continue
        atr_pass += 1

        news_score = news_client.score_symbol(symbol, days=5)
        df.loc[df.index[-1], "news_sentiment_score"] = news_score

        candidates.append({
            "symbol": symbol,
            "df": df,
            "setup": setup,
            "sector": row["sector"],
            "sector_momentum_score": float(row["sector_momentum_score"]),
        })

    if not candidates:
        payload["scan_summary"] = {
            "total_universe": total_universe,
            "history_loaded": fetched_history,
            "liquid_pass": liquid_pass,
            "setup_detected": setup_detected,
            "atr_pass": atr_pass,
            "final_candidates": 0,
        }
        payload["message"] = "No confirmed first-pullback setups found today."
        write_report(out_dir / "report.md", payload)
        return payload

    print(f"[5/6] Training model (GPU={settings.use_gpu}) and ranking...", flush=True)
    train_df = pd.concat(training_rows, ignore_index=True)
    model_bundle = train_walk_forward(
        train_df.dropna(subset=FEATURE_COLUMNS + ["target"]),
        use_gpu=settings.use_gpu,
    )

    ranked_all: List[Dict] = []
    for c in candidates:
        symbol = c["symbol"]
        df = c["df"]
        setup = c["setup"]
        idx = df.index[-1]
        df.loc[idx, "pullback_depth_atr"] = setup.pullback_depth_atr
        df.loc[idx, "days_since_breakout"] = setup.days_since_breakout

        prob = predict_probability(model_bundle.model, df.loc[idx])
        trend_strength = setup.trend_strength
        sector_strength = float(np.clip(c["sector_momentum_score"] + 0.5, 0.1, 1.5))
        confirmation_strength = setup.confirmation_strength
        rank_score = prob * trend_strength * sector_strength * confirmation_strength

        entry = float(df.loc[idx, "close"])
        atr = float(df.loc[idx, "atr"])
        stop = entry - atr
        target_low = entry + 1.5 * atr
        target_high = entry + 2.0 * atr
        qty = _position_size(settings.capital, settings.risk_per_trade, entry, stop)
        rr = (target_low - entry) / max(entry - stop, 1e-6)

        save_stock_chart(out_dir / f"{symbol}_chart.png", symbol, df, setup.breakout_idx, setup.pullback_idx, setup.confirmation_idx)
        explanation = build_explanation(symbol, df.loc[idx], setup, prob, "Bullish", rr)

        ranked_all.append({
            "symbol": symbol,
            "sector": c["sector"],
            "probability": prob,
            "rank_score": rank_score,
            "entry_price": entry,
            "stop_loss": stop,
            "target_low": target_low,
            "target_high": target_high,
            "position_size": qty,
            "trend_strength": trend_strength,
            "sector_strength": sector_strength,
            "confirmation_strength": confirmation_strength,
            "explanation": explanation,
        })

    ranked_all = sorted(ranked_all, key=lambda x: x["rank_score"], reverse=True)
    ranked = ranked_all[: settings.top_n]

    save_sector_heatmap(out_dir / "sector_heatmap.png", pd.DataFrame(ranked_all)[["sector", "probability"]])

    ret_map = {}
    for r in ranked:
        ret_map[r["symbol"]] = symbol_frames[r["symbol"]]["close"].pct_change().tail(60).reset_index(drop=True)
    corr_input = pd.DataFrame(ret_map).dropna(how="any")
    _, corr_warnings = save_correlation_heatmap(out_dir / "correlation_heatmap.png", corr_input)

    print("[6/6] Backtesting and saving outputs...", flush=True)
    backtest_source = train_df.copy()
    backtest_source["probability"] = model_bundle.model.predict_proba(backtest_source[FEATURE_COLUMNS].fillna(0.0).values)[:, 1]
    backtest_source["rank_score"] = backtest_source["probability"] * 0.8
    bt = run_portfolio_rotation_backtest(backtest_source, settings.capital, settings.risk_per_trade, top_n=settings.top_n)
    save_equity_curve(out_dir / "equity_curve.png", bt.equity_curve)

    payload.update({
        "scan_summary": {
            "total_universe": total_universe,
            "history_loaded": fetched_history,
            "liquid_pass": liquid_pass,
            "setup_detected": setup_detected,
            "atr_pass": atr_pass,
            "final_candidates": len(ranked),
        },
        "candidates": ranked,
        "correlation_warnings": corr_warnings,
        "backtest": {
            "cagr": bt.cagr,
            "max_drawdown": bt.max_drawdown,
            "sharpe": bt.sharpe,
            "win_rate": bt.win_rate,
            "expectancy_r": bt.expectancy_r,
        },
        "cv_score_mean": float(np.mean(model_bundle.cv_scores)),
        "output_dir": str(out_dir),
    })

    write_report(out_dir / "report.md", payload)
    return payload








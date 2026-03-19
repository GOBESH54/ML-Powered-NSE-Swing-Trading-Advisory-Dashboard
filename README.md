# Swing Advisory Dashboard (NSE, Upstox)

Advisory-only swing trading decision-support system (no auto-order placement).

## What it does each day

1. Regime filter: NIFTY50 close > SMA200.
2. If bullish: scans NSE tradable universe from Upstox instruments.
3. Detects fresh breakout + first pullback + bullish confirmation.
4. Predicts probability of >=1.5 ATR move in next 5 sessions using XGBoost.
5. Ranks top 10 by: `probability * trend_strength * sector_strength * confirmation_strength`.
6. Produces:
- per-stock 120D chart snapshots,
- sector heatmap,
- 60-day correlation matrix,
- structured explanations and manual risk advisory,
- 1-year portfolio-rotation backtest (CAGR, MDD, Sharpe, win-rate, expectancy, equity curve).

## Manual-only policy

- Advisory only.
- No API order placement.
- User executes trades manually in Upstox.

## Setup (Python 3.11.9)

```bash
pip install -r requirements.txt
```

Create `.env`:

```env
UPSTOX_ACCESS_TOKEN=...
UPSTOX_API_KEY=...
UPSTOX_API_SECRET=...
UPSTOX_REDIRECT_URI=http://localhost:8000/callback
NEWS_API_KEY=...
CAPITAL=1000000
RISK_PER_TRADE=0.02
UNIVERSE_LIMIT=0
USE_GPU=1
FETCH_WORKERS=10
API_TIMEOUT_SECONDS=20
OUTPUT_DIR=outputs
```

Run:

```bash
python main.py
```

Output is generated in `outputs/YYYYMMDD/`.

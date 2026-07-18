# ML-Powered NSE Swing Trading Advisory Dashboard

Advisory-only swing trading decision-support system (no auto-order placement).

## Stack

| Layer | Technology |
|-------|-----------|
| ML Pipeline | Python 3.11.9 · XGBoost · pandas · matplotlib |
| Backend API | Node.js · Express · TypeScript |
| Frontend | React · TypeScript · Vite |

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

---

## Project Structure

```
.
├── swing_dashboard/        # Python ML pipeline
│   ├── pipeline.py
│   ├── signals.py
│   ├── indicators.py
│   ├── modeling.py
│   ├── backtest.py
│   ├── reporting.py
│   ├── data_clients.py
│   └── config.py
├── backend/                # Node.js + Express + TypeScript API
│   └── src/index.ts
├── frontend/               # React + TypeScript + Vite dashboard
│   └── src/
│       ├── App.tsx
│       ├── api.ts
│       ├── types.ts
│       └── components/
├── main.py
├── requirements.txt
└── .env
```

---

## Setup

### 1. Python pipeline

```bash
pip install -r requirements.txt
```

### 2. Backend (Node.js + TypeScript)

```bash
cd backend
npm install
npm run dev        # runs on http://localhost:4000
```

### 3. Frontend (React + TypeScript)

```bash
cd frontend
npm install
npm run dev        # runs on http://localhost:5173
```

---

## Environment Variables

Create `.env` in the project root:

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
BACKEND_PORT=4000
```

---

## Backend API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/status` | Health check |
| GET | `/api/latest` | Latest run payload (JSON) |
| GET | `/api/runs` | List all run dates |
| GET | `/api/run/:date` | Specific run e.g. `20260319` |
| POST | `/api/run-scan` | Trigger Python scan, stream logs via SSE |
| GET | `/outputs/:date/*` | Serve chart PNG images |

---

## Usage

1. Open `http://localhost:5173` in your browser.
2. The dashboard auto-loads the latest run.
3. Click **▶ Run Now** to trigger a fresh Python scan with live log streaming.
4. Switch between past runs using the date selector in the header.
5. Click any candidate row to expand explanation and strength bars.
6. Click 📈 to view the 120D chart for that stock.

> Output is generated in `outputs/YYYYMMDD/`.

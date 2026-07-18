import { useEffect, useState, useCallback } from "react";
import { DashboardPayload } from "./types";
import { fetchLatest, fetchRun, fetchRuns, streamScan } from "./api";
import ScanSummaryCard from "./components/ScanSummaryCard";
import BacktestCard from "./components/BacktestCard";
import CandidatesTable from "./components/CandidatesTable";
import CorrelationWarnings from "./components/CorrelationWarnings";
import ScanPanel from "./components/ScanPanel";
import RunSelector from "./components/RunSelector";
import "./App.css";

export default function App() {
  const [payload, setPayload] = useState<DashboardPayload | null>(null);
  const [runs, setRuns] = useState<string[]>([]);
  const [selectedRun, setSelectedRun] = useState<string>("");
  const [error, setError] = useState<string>("");
  const [logs, setLogs] = useState<string[]>([]);
  const [scanning, setScanning] = useState(false);

  const loadRuns = useCallback(async () => {
    const r = await fetchRuns();
    setRuns(r);
    return r;
  }, []);

  useEffect(() => {
    fetchLatest()
      .then((p) => {
        setPayload(p);
        const date = p.run_date?.replace(/-/g, "") ?? "";
        setSelectedRun(date);
        loadRuns();
      })
      .catch((e) => setError(e.message));
  }, [loadRuns]);

  const handleRunChange = async (date: string) => {
    setSelectedRun(date);
    setError("");
    try {
      const p = await fetchRun(date);
      setPayload(p);
    } catch (e: unknown) {
      setError(String(e));
    }
  };

  const handleStartScan = () => {
    setLogs([]);
    setScanning(true);
    setError("");
    const stop = streamScan(
      (line) => setLogs((prev) => [...prev, line]),
      async (p) => {
        setScanning(false);
        if (p) {
          setPayload(p);
          const r = await loadRuns();
          const date = p.run_date?.replace(/-/g, "") ?? "";
          if (r.includes(date)) setSelectedRun(date);
        }
        stop();
      },
      (msg) => {
        setScanning(false);
        setError(msg);
        stop();
      }
    );
  };

  const regime = payload?.market_regime ?? "";
  const isBullish = regime === "Bullish";

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-left">
          <h1>📊 Swing Advisory Dashboard</h1>
          <span className="subtitle">NSE · Upstox · Advisory Only</span>
        </div>
        <div className="header-right">
          {payload && (
            <span className={`regime-badge ${isBullish ? "bullish" : "bearish"}`}>
              {isBullish ? "🟢" : "🔴"} {regime}
            </span>
          )}
          <RunSelector runs={runs} selected={selectedRun} onChange={handleRunChange} />
        </div>
      </header>

      <main className="app-main">
        <ScanPanel logs={logs} running={scanning} onStart={handleStartScan} />

        {error && <div className="error-banner">⚠️ {error}</div>}

        {payload?.message && !payload.candidates && (
          <div className="info-banner">{payload.message}</div>
        )}

        {payload?.scan_summary && (
          <ScanSummaryCard summary={payload.scan_summary} />
        )}

        {payload?.candidates && payload.candidates.length > 0 && (
          <CandidatesTable
            candidates={payload.candidates}
            runDate={selectedRun}
          />
        )}

        {payload?.backtest && (
          <BacktestCard stats={payload.backtest} cvScore={payload.cv_score_mean} />
        )}

        {payload?.correlation_warnings && (
          <CorrelationWarnings warnings={payload.correlation_warnings} />
        )}

        {payload?.output_dir && (
          <div className="card charts-section">
            <h2>Charts</h2>
            <div className="chart-links">
              <a href={`/outputs/${selectedRun}/sector_heatmap.png`} target="_blank" rel="noreferrer">🗺 Sector Heatmap</a>
              <a href={`/outputs/${selectedRun}/correlation_heatmap.png`} target="_blank" rel="noreferrer">🔗 Correlation Matrix</a>
              <a href={`/outputs/${selectedRun}/equity_curve.png`} target="_blank" rel="noreferrer">📈 Equity Curve</a>
            </div>
          </div>
        )}
      </main>

      <footer className="app-footer">
        Advisory only · No auto-order placement · Manual execution in Upstox
      </footer>
    </div>
  );
}

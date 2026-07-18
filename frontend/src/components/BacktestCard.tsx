import { BacktestStats } from "../types";

interface Props { stats: BacktestStats; cvScore?: number; }

export default function BacktestCard({ stats, cvScore }: Props) {
  const items = [
    { label: "CAGR", value: `${stats.cagr.toFixed(2)}%` },
    { label: "Max Drawdown", value: `${stats.max_drawdown.toFixed(2)}%` },
    { label: "Sharpe", value: stats.sharpe.toFixed(2) },
    { label: "Win Rate", value: `${stats.win_rate.toFixed(2)}%` },
    { label: "Expectancy (R)", value: stats.expectancy_r.toFixed(2) },
    ...(cvScore !== undefined ? [{ label: "CV Score", value: cvScore.toFixed(3) }] : []),
  ];
  return (
    <div className="card">
      <h2>Backtest — Last 1 Year</h2>
      <div className="stat-grid">
        {items.map((item) => (
          <div key={item.label} className="stat-item">
            <span className="stat-value">{item.value}</span>
            <span className="stat-label">{item.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

import { ScanSummary } from "../types";

interface Props { summary: ScanSummary; }

export default function ScanSummaryCard({ summary }: Props) {
  const items = [
    { label: "Universe", value: summary.total_universe },
    { label: "History Loaded", value: summary.history_loaded },
    { label: "Liquid Pass", value: summary.liquid_pass },
    { label: "Setup Detected", value: summary.setup_detected },
    { label: "ATR Pass", value: summary.atr_pass },
    { label: "Final Candidates", value: summary.final_candidates },
  ];
  return (
    <div className="card">
      <h2>Scan Summary</h2>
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

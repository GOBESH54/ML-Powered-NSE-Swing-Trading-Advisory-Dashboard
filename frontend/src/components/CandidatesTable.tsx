import { useState } from "react";
import { Candidate } from "../types";

interface Props { candidates: Candidate[]; runDate: string; }

export default function CandidatesTable({ candidates, runDate }: Props) {
  const [expanded, setExpanded] = useState<string | null>(null);

  return (
    <div className="card">
      <h2>Top {candidates.length} Candidates</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Symbol</th>
              <th>Sector</th>
              <th>Prob</th>
              <th>Score</th>
              <th>Entry</th>
              <th>Stop</th>
              <th>Target</th>
              <th>Qty</th>
              <th>Chart</th>
            </tr>
          </thead>
          <tbody>
            {candidates.map((c, i) => (
              <>
                <tr
                  key={c.symbol}
                  className="clickable"
                  onClick={() => setExpanded(expanded === c.symbol ? null : c.symbol)}
                >
                  <td>{i + 1}</td>
                  <td><strong>{c.symbol}</strong></td>
                  <td>{c.sector}</td>
                  <td><span className="badge">{(c.probability * 100).toFixed(1)}%</span></td>
                  <td>{c.rank_score.toFixed(3)}</td>
                  <td>₹{c.entry_price.toFixed(2)}</td>
                  <td className="stop">₹{c.stop_loss.toFixed(2)}</td>
                  <td className="target">₹{c.target_low.toFixed(2)}–{c.target_high.toFixed(2)}</td>
                  <td>{c.position_size}</td>
                  <td>
                    <a
                      href={`/outputs/${runDate}/${c.symbol}_chart.png`}
                      target="_blank"
                      rel="noreferrer"
                      onClick={(e) => e.stopPropagation()}
                    >
                      📈
                    </a>
                  </td>
                </tr>
                {expanded === c.symbol && (
                  <tr key={`${c.symbol}-exp`} className="explanation-row">
                    <td colSpan={10}>
                      <div className="explanation">{c.explanation}</div>
                      <div className="strength-bars">
                        <StrengthBar label="Trend" value={c.trend_strength} />
                        <StrengthBar label="Sector" value={Math.min(c.sector_strength, 1)} />
                        <StrengthBar label="Confirmation" value={c.confirmation_strength} />
                      </div>
                    </td>
                  </tr>
                )}
              </>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function StrengthBar({ label, value }: { label: string; value: number }) {
  return (
    <div className="strength-bar-row">
      <span>{label}</span>
      <div className="bar-bg">
        <div className="bar-fill" style={{ width: `${(value * 100).toFixed(0)}%` }} />
      </div>
      <span>{(value * 100).toFixed(0)}%</span>
    </div>
  );
}

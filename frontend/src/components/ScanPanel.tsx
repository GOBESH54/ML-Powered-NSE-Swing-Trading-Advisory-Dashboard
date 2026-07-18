import { useEffect, useRef } from "react";

interface Props {
  logs: string[];
  running: boolean;
  onStart: () => void;
}

export default function ScanPanel({ logs, running, onStart }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  return (
    <div className="card scan-panel">
      <div className="scan-header">
        <h2>Run Scan</h2>
        <button onClick={onStart} disabled={running} className="run-btn">
          {running ? "⏳ Running…" : "▶ Run Now"}
        </button>
      </div>
      <p className="advisory-note">⚠️ Advisory only — no orders are placed automatically.</p>
      {logs.length > 0 && (
        <div className="log-box">
          {logs.map((l, i) => <div key={i} className="log-line">{l}</div>)}
          <div ref={bottomRef} />
        </div>
      )}
    </div>
  );
}

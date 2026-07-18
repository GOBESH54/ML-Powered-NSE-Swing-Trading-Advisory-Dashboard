interface Props {
  runs: string[];
  selected: string;
  onChange: (date: string) => void;
}

export default function RunSelector({ runs, selected, onChange }: Props) {
  if (runs.length === 0) return null;
  return (
    <div className="run-selector">
      <label htmlFor="run-select">Run date:</label>
      <select
        id="run-select"
        value={selected}
        onChange={(e) => onChange(e.target.value)}
      >
        {runs.map((r) => (
          <option key={r} value={r}>
            {r.slice(0, 4)}-{r.slice(4, 6)}-{r.slice(6, 8)}
          </option>
        ))}
      </select>
    </div>
  );
}

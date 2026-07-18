interface Props { warnings: [string, string, number][]; }

export default function CorrelationWarnings({ warnings }: Props) {
  return (
    <div className="card">
      <h2>Correlation Warnings</h2>
      {warnings.length === 0 ? (
        <p className="ok">✅ No pair above 0.75 correlation.</p>
      ) : (
        <ul>
          {warnings.map(([a, b, v]) => (
            <li key={`${a}-${b}`}>
              <strong>{a}</strong> vs <strong>{b}</strong>: {v.toFixed(2)} — consider diversification
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

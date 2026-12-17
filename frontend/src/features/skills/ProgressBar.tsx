/** Progress as text plus a bar; the text carries the value, the bar is decoration. */
export function ProgressBar({ value }: { value: number }) {
  return (
    <div className="progress">
      <span className="progress-value">{value}%</span>
      <span className="progress-track" aria-hidden="true">
        <span className="progress-fill" style={{ width: `${value}%` }} />
      </span>
      {value === 100 && <span className="badge">Completed</span>}
    </div>
  );
}

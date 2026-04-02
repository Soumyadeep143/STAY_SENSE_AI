export default function SafetyIndicator({ safety, crimeRate }) {
  return (
    <div className="tag safety-tag">
      Safety: {safety ?? "unknown"} · Crime: {crimeRate || "unknown"}
    </div>
  );
}

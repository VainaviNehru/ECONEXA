export default function KpiCard({ title, value, detail }) {
  return (
    <article className="kpi-card">
      <span className="kpi-title">{title}</span>
      <strong className="kpi-value">{value ?? "—"}</strong>
      <span className="kpi-detail">{detail}</span>
    </article>
  );
}

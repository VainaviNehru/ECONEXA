const navigation = [
  "Overview",
  "Regional Intelligence",
  "Education & Skills",
  "Employment Trends",
  "Historical PLFS",
  "Statistical Analysis",
  "Forecasting",
  "Data Quality",
];

export default function Sidebar({ active, onChange }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">E</div>
        <div>
          <strong>ECONEXA</strong>
          <span>Workforce Intelligence</span>
        </div>
      </div>
      <nav aria-label="Primary navigation">
        {navigation.map((item) => (
          <button
            key={item}
            type="button"
            className={active === item ? "nav-item active" : "nav-item"}
            onClick={() => onChange(item)}
          >
            {item}
          </button>
        ))}
      </nav>
    </aside>
  );
}

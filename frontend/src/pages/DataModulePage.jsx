import { useEffect, useState } from "react";
import Plot from "../components/LazyPlot";
import EmptyState from "../components/EmptyState";
import KpiCard from "../components/KpiCard";
import {
  getEducationEda,
  getEducationRegional,
  getImportRuns,
  getSources,
  getStatisticsMetadata,
  getWorkforceEda,
} from "../services/api";
import { downloadCsv } from "../services/exports";
import {
  formatImportRejectionSummary,
  isEducationFilterReady,
  reconcileEducationFilters,
} from "../utils/filters";

const TITLES = {
  "Regional Intelligence": "Regional workforce and education intelligence",
  "Education & Skills": "Education supply and skills evidence",
  "Employment Trends": "Employment estimates and trends",
  Forecasting: "Forecasting readiness",
  "Data Quality": "Dataset quality and provenance",
};

const WORKFORCE_INDICATORS = [
  { value: "lfpr", label: "LFPR", field: "Labour Force Participation Rate" },
  { value: "wpr", label: "WPR", field: "Worker Population Ratio" },
  { value: "unemployment_rate", label: "Unemployment rate", field: "Unemployment Rate" },
];

function ModuleFilters({ metadata, filters, onChange, active }) {
  const editions = metadata?.education?.report_editions || [];
  const edition = editions.find((item) => item.id === filters.reportEdition);
  const showCategory = active === "Regional Intelligence" || active === "Employment Trends";
  const showIndicator = active === "Regional Intelligence";
  const showYear = active !== "Employment Trends";

  return (
    <div className="filters-row">
      <label className="filter-field">
        Report edition
        <select
          value={filters.reportEdition}
          onChange={(event) =>
            onChange((current) =>
              reconcileEducationFilters(
                { ...current, reportEdition: event.target.value },
                metadata,
              ),
            )
          }
        >
          {editions.map((item) => (
            <option key={item.id} value={item.id}>{item.id}</option>
          ))}
        </select>
      </label>
      {showYear && (
        <label className="filter-field">
          Academic year
          <select
            value={filters.academicYear}
            onChange={(event) =>
              onChange((current) => ({ ...current, academicYear: event.target.value }))
            }
          >
            {(edition?.academic_years || []).map((year) => (
              <option key={year} value={year}>{year}</option>
            ))}
          </select>
        </label>
      )}
      {showCategory && (
        <label className="filter-field">
          Category
          <select
            value={filters.category}
            onChange={(event) =>
              onChange((current) => ({ ...current, category: event.target.value }))
            }
          >
            {(edition?.categories || []).map((category) => (
              <option key={category} value={category}>{category}</option>
            ))}
          </select>
        </label>
      )}
      {showIndicator && (
        <label className="filter-field">
          Indicator
          <select
            value={filters.indicator}
            onChange={(event) =>
              onChange((current) => ({ ...current, indicator: event.target.value }))
            }
          >
            <option value="ger">GER (%)</option>
            <option value="gpi">GPI (ratio)</option>
          </select>
        </label>
      )}
    </div>
  );
}

function WorkforceFilters({ metadata, filters, onChange }) {
  const dimensions = metadata?.workforce?.dimensions || {};
  const ageGroups = dimensions.age_groups || [];
  const ruralUrban = dimensions.rural_urban || [];
  const genders = dimensions.genders || [];
  const geographyLevels = dimensions.geography_levels || [];
  return (
    <div className="filters-row">
      <label className="filter-field">
        Workforce indicator
        <select
          value={filters.indicator}
          onChange={(event) => onChange((current) => ({ ...current, indicator: event.target.value }))}
        >
          {WORKFORCE_INDICATORS.map((item) => (
            <option key={item.value} value={item.value}>{item.label}</option>
          ))}
        </select>
      </label>
      <label className="filter-field">
        Age group
        <select
          value={filters.ageGroup}
          onChange={(event) => onChange((current) => ({ ...current, ageGroup: event.target.value }))}
        >
          {ageGroups.map((age) => <option key={age} value={age}>{age}</option>)}
        </select>
      </label>
      <label className="filter-field">
        Area
        <select
          value={filters.ruralUrban}
          onChange={(event) => onChange((current) => ({ ...current, ruralUrban: event.target.value }))}
        >
          {ruralUrban.map((area) => <option key={area} value={area}>{area}</option>)}
        </select>
      </label>
      <label className="filter-field">
        Gender
        <select
          value={filters.gender}
          onChange={(event) => onChange((current) => ({ ...current, gender: event.target.value }))}
        >
          {genders.map((gender) => <option key={gender} value={gender}>{gender}</option>)}
        </select>
      </label>
      <label className="filter-field">
        Geography
        <select
          value={filters.geographyLevel}
          onChange={(event) => onChange((current) => ({ ...current, geographyLevel: event.target.value }))}
        >
          {geographyLevels.map((level) => (
            <option key={level} value={level}>{level === "country" ? "All India" : "State / UT"}</option>
          ))}
        </select>
      </label>
    </div>
  );
}

function WorkforceChart({ payload }) {
  const rows = [...(payload?.records || [])].sort((first, second) => first.value - second.value);
  if (!rows.length) {
    return <EmptyState title="No published estimates for these filters" detail="Choose a dimension combination available in the PLFS 2025 tables." />;
  }
  const hasRanks = rows.every((row) => row.rank_low_to_high != null);
  const chartHeight = Math.max(300, rows.length * 24);
  return (
    <Plot
      data={[{
        x: rows.map((row) => row.value),
        y: rows.map((row) => row.geography),
        customdata: rows.map((row) => [row.rank_low_to_high, row.rank_high_to_low]),
        type: "bar",
        orientation: "h",
        marker: { color: "#44b89a" },
        hovertemplate: hasRanks
          ? `%{y}<br>${payload.indicator_label}: %{x:.1f}%<br>Rank low→high: %{customdata[0]}<br>Rank high→low: %{customdata[1]}<extra></extra>`
          : `%{y}<br>${payload.indicator_label}: %{x:.1f}%<extra></extra>`,
      }]}
      layout={{
        autosize: true,
        height: chartHeight,
        margin: { l: 190, r: 28, t: 12, b: 48 },
        paper_bgcolor: "#101923",
        plot_bgcolor: "#101923",
        font: { color: "#dce5ee", size: 11 },
        xaxis: { title: `${payload.indicator_label} (%)`, gridcolor: "#263541" },
        yaxis: { autorange: "reversed", gridcolor: "#263541" },
        showlegend: false,
      }}
      config={{ responsive: true, displayModeBar: false }}
      style={{ width: "100%", height: `${chartHeight}px` }}
    />
  );
}

function WorkforceEstimatePanel({
  payload,
  filters,
  loading,
  error,
  onExport,
}) {
  return (
    <section className="chart-card">
      <div className="card-header">
        <div>
          <span className="card-kicker">Published workforce estimates</span>
          <h2>{payload?.indicator_label || "PLFS indicator"} · {payload?.reference_period || "2025"}</h2>
        </div>
        <button type="button" className="action-button" disabled={!payload?.records?.length} onClick={onExport}>
          Export CSV
        </button>
      </div>
      {loading ? (
        <div className="page-state">Loading PLFS published estimates…</div>
      ) : error ? (
        <div className="page-state error-state">
          <strong>Workforce data unavailable</strong>
          <span>{error}</span>
        </div>
      ) : (
        <>
          <KpiCard
            title="Published estimates"
            value={payload?.pagination?.valid_observations ?? 0}
            detail={`${filters.geographyLevel === "country" ? "All India" : "State / UT"} records matching filters`}
          />
          <WorkforceChart payload={payload} />
          <p className="method-note">
            Source: <a href={payload?.source_url} target="_blank" rel="noreferrer">{payload?.source}</a>;
            reference period {payload?.reference_period}. Values are source-reported estimates,
            not respondent counts. The All India estimate is published separately; state rates
            must not be averaged to construct it. District, sector and occupation breakdowns,
            sample sizes and design-adjusted uncertainty are not loaded.
          </p>
        </>
      )}
    </section>
  );
}

function GeographyChart({ results, indicator }) {
  if (!results?.length) {
    return <EmptyState title="No regional observations" detail="Try another validated report edition or period." />;
  }
  const visible = results.slice(0, 25);
  return (
    <Plot
      data={[{
        x: visible.map((row) => row.value),
        y: visible.map((row) => row.geography),
        type: "bar",
        orientation: "h",
        marker: { color: "#44b89a" },
        hovertemplate: `%{y}<br>${indicator.toUpperCase()}: %{x:.2f}<extra></extra>`,
      }]}
      layout={{
        autosize: true,
        height: Math.max(300, visible.length * 24),
        margin: { l: 150, r: 24, t: 12, b: 48 },
        paper_bgcolor: "#101923",
        plot_bgcolor: "#101923",
        font: { color: "#dce5ee", size: 11 },
        xaxis: { title: indicator === "ger" ? "GER (%)" : "GPI (ratio)", gridcolor: "#263541" },
        yaxis: { autorange: "reversed", gridcolor: "#263541" },
        showlegend: false,
      }}
      config={{ responsive: true, displayModeBar: false }}
      style={{ width: "100%", height: `${Math.max(300, visible.length * 24)}px` }}
    />
  );
}

export default function DataModulePage({ active }) {
  const [metadata, setMetadata] = useState(null);
  const [filters, setFilters] = useState({
    reportEdition: "aishe-2023-24",
    academicYear: "2023-24",
    category: "All",
    indicator: "ger",
  });
  const [payload, setPayload] = useState(null);
  const [workforceFilters, setWorkforceFilters] = useState({
    indicator: "lfpr",
    ageGroup: "all ages",
    ruralUrban: "all",
    gender: "person",
    geographyLevel: "state_or_ut",
  });
  const [workforcePayload, setWorkforcePayload] = useState(null);
  const [workforceLoading, setWorkforceLoading] = useState(false);
  const [workforceError, setWorkforceError] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let activeRequest = true;
    getStatisticsMetadata()
      .then((result) => {
        if (activeRequest) setMetadata(result);
      })
      .catch((requestError) => {
        if (activeRequest) {
          setError(requestError.message);
          setLoading(false);
        }
      });
    return () => {
      activeRequest = false;
    };
  }, []);

  useEffect(() => {
    if (!metadata) return;
    setFilters((current) => {
      const reconciled = reconcileEducationFilters(current, metadata);
      if (
        reconciled.reportEdition === current.reportEdition &&
        reconciled.academicYear === current.academicYear &&
        reconciled.category === current.category
      ) {
        return current;
      }
      return reconciled;
    });
  }, [metadata]);

  useEffect(() => {
    if (!metadata) return undefined;
    if (active === "Forecasting") {
      setPayload(null);
      setError("");
      setLoading(false);
      return undefined;
    }
    if (
      active !== "Data Quality" &&
      !metadata.education?.report_editions?.length
    ) {
      setPayload(null);
      setLoading(false);
      return undefined;
    }
    if (
      active !== "Data Quality" &&
      !isEducationFilterReady(filters, metadata)
    ) {
      return undefined;
    }

    let activeRequest = true;
    setLoading(true);
    setError("");
    let request;
    if (active === "Regional Intelligence") {
      request = getEducationRegional(filters);
    } else if (active === "Education & Skills") {
      request = getEducationEda({
        indicator: "ger",
        reportEdition: filters.reportEdition,
        academicYear: filters.academicYear,
        geographyLevel: "state_or_ut",
        gender: "Both",
      });
    } else if (active === "Employment Trends") {
      request = getEducationEda({
        indicator: "ger",
        reportEdition: filters.reportEdition,
        category: filters.category,
        geographyLevel: "state_or_ut",
        gender: "Both",
      });
    } else if (active === "Data Quality") {
      request = Promise.all([getSources(), getImportRuns()]).then(
        ([sources, imports]) => ({ sources, imports }),
      );
    } else {
      request = Promise.reject(new Error(`Unknown dashboard module: ${active}`));
    }
    request
      .then((result) => {
        if (activeRequest) setPayload(result);
      })
      .catch((requestError) => {
        if (activeRequest) {
          setPayload(null);
          setError(requestError.message);
        }
      })
      .finally(() => {
        if (activeRequest) setLoading(false);
      });
    return () => {
      activeRequest = false;
    };
  }, [active, filters, metadata]);

  useEffect(() => {
    if (
      !metadata?.workforce?.available ||
      !["Regional Intelligence", "Employment Trends"].includes(active)
    ) {
      setWorkforcePayload(null);
      setWorkforceLoading(false);
      setWorkforceError("");
      return undefined;
    }

    let activeRequest = true;
    setWorkforceLoading(true);
    setWorkforceError("");
    getWorkforceEda({
      indicator: workforceFilters.indicator,
      period: metadata.workforce.reference_periods?.[0] || "2025",
      ageGroup: workforceFilters.ageGroup,
      ruralUrban: workforceFilters.ruralUrban,
      gender: workforceFilters.gender,
      geographyLevel: workforceFilters.geographyLevel,
    })
      .then((result) => {
        if (activeRequest) setWorkforcePayload(result);
      })
      .catch((requestError) => {
        if (activeRequest) {
          setWorkforcePayload(null);
          setWorkforceError(requestError.message);
        }
      })
      .finally(() => {
        if (activeRequest) setWorkforceLoading(false);
      });
    return () => {
      activeRequest = false;
    };
  }, [active, metadata, workforceFilters]);

  const exportRegional = () => {
    downloadCsv(
      "econexa-regional-education-indicators.csv",
      (payload?.results || []).map((row) => ({
        report_edition: filters.reportEdition,
        academic_year: filters.academicYear,
        category: filters.category,
        indicator: filters.indicator,
        geography: row.geography,
        value: row.value,
        unit: payload.unit,
        source: "AISHE",
      })),
    );
  };
  const exportImports = () => {
    downloadCsv(
      "econexa-dataset-imports.csv",
      (payload?.imports || []).map((item) => ({
        dataset_key: item.dataset_key,
        filename: item.original_filename,
        import_status: item.import_status,
        validation_status: item.validation_status,
        records: item.record_count,
        inserted: item.inserted_count,
        rejected: item.rejected_count,
        sha256: item.sha256,
        started_at: item.started_at,
      })),
    );
  };
  const exportWorkforce = () => {
    downloadCsv(
      "econexa-plfs-2025-workforce-estimates.csv",
      (workforcePayload?.records || []).map((row) => ({
        reference_period: workforcePayload.reference_period,
        indicator: workforcePayload.indicator,
        geography: row.geography,
        geography_level: row.geography_level,
        state_code: row.state_code,
        value: row.value,
        unit: row.unit,
        source: workforcePayload.source,
        filters: JSON.stringify(workforcePayload.filters),
      })),
    );
  };

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Official workforce and education data</span>
          <h1>{TITLES[active] || active}</h1>
        </div>
        <button type="button" className="action-button" onClick={() => window.print()}>
          Print / Save PDF
        </button>
      </header>

      <p className="method-note module-limitations">
        PLFS 2025 published state/UT workforce estimates are available alongside AISHE
        education indicators. Unit-level PLFS microdata, district estimates, survey-design
        fields and skill-demand series are not loaded. AISHE enrolment indicators are not
        employment or employability results.
      </p>

      {active !== "Data Quality" && active !== "Forecasting" && (
        <ModuleFilters
          metadata={metadata}
          filters={filters}
          onChange={setFilters}
          active={active}
        />
      )}
      {["Regional Intelligence", "Employment Trends"].includes(active) && metadata?.workforce?.available && (
        <WorkforceFilters
          metadata={metadata}
          filters={workforceFilters}
          onChange={setWorkforceFilters}
        />
      )}

      {error ? (
        <div className="page-state error-state">
          <strong>Module data unavailable</strong>
          <span>{error}</span>
        </div>
      ) : loading ? (
        <div className="page-state">Loading validated module data…</div>
      ) : active === "Forecasting" ? (
        <>
          <div className="kpi-grid">
            <KpiCard
              title="Workforce periods loaded"
              value={metadata?.forecasting?.workforce_periods_available ?? metadata?.workforce?.reference_periods?.length ?? 0}
              detail={(metadata?.workforce?.reference_periods || []).join(", ") || "None"}
            />
            <KpiCard
              title="Minimum required"
              value={metadata?.forecasting?.minimum_periods_required ?? 4}
              detail="Compatible periods for chronological holdout"
            />
            <KpiCard
              title="Persisted forecast runs"
              value={metadata?.forecasting?.persisted_runs ?? 0}
              detail="Database forecast_runs records"
            />
            <KpiCard
              title="Forecasting status"
              value={metadata?.forecasting?.available ? "Ready" : "Unavailable"}
              detail="No fabricated predictions emitted"
            />
          </div>
          <section className="chart-card">
            <EmptyState
              title="Workforce forecasts are not available"
              detail={
                metadata?.forecasting?.reason ||
                "Only PLFS 2025 annual state aggregates are loaded, not a compatible historical workforce time series. Education GER/GPI series are not used as substitutes for workforce outcomes."
              }
            />
            <p className="method-note">
              {metadata?.forecasting?.education_series_excluded ||
                "Existing chronological baseline utilities are not exposed as forecasts until an appropriate, compatible target series passes data-quality and backtesting checks."}
            </p>
          </section>
        </>
      ) : active === "Regional Intelligence" ? (
        <>
          <div className="kpi-grid">
            <KpiCard title="Matched geographies" value={payload?.page?.total || 0} detail={`${filters.reportEdition}; ${filters.academicYear}`} />
            <KpiCard title="Indicator" value={filters.indicator.toUpperCase()} detail={payload?.unit || ""} />
            <KpiCard title="Category" value={filters.category} detail="AISHE-reported education group" />
            <KpiCard title="Boundary files" value="Unavailable" detail="No verified GIS boundary dataset is present" />
          </div>
          <section className="chart-card">
            <div className="card-header">
              <div><span className="card-kicker">Regional comparison</span><h2>State and UT values · {filters.academicYear}</h2></div>
              <button type="button" className="action-button" disabled={!payload?.results?.length} onClick={exportRegional}>Export CSV</button>
            </div>
            <GeographyChart results={payload?.results} indicator={filters.indicator} />
            <p className="method-note">Source: AISHE {filters.reportEdition}; category: {filters.category}. {payload?.interpretation} No district or map view is available without validated district observations and matching boundaries.</p>
          </section>
          {metadata?.workforce?.available && (
            <WorkforceEstimatePanel
              payload={workforcePayload}
              filters={workforceFilters}
              loading={workforceLoading}
              error={workforceError}
              onExport={exportWorkforce}
            />
          )}
        </>
      ) : active === "Education & Skills" ? (
        <>
          <div className="kpi-grid">
            <KpiCard title="Loaded observations" value={payload?.summary?.count ?? 0} detail={`GER, ${filters.reportEdition}`} />
            <KpiCard title="Mean GER" value={payload?.summary?.mean?.toFixed(2) ?? "—"} detail="Percent; state/UT aggregates" />
            <KpiCard title="Observed categories" value={payload?.by_category?.length ?? 0} detail="AISHE report groupings" />
            <KpiCard title="IQR outliers" value={payload?.outliers?.outlier_count ?? 0} detail="Flagged for investigation; not removed" />
          </div>
          <section className="chart-card">
            <div className="card-header"><div><span className="card-kicker">Education supply</span><h2>GER by AISHE category</h2></div></div>
            {payload?.by_category?.length ? (
              <Plot
                data={[{
                  x: payload.by_category.map((row) => row.mean),
                  y: payload.by_category.map((row) => row.group),
                  type: "bar",
                  orientation: "h",
                  marker: { color: "#44b89a" },
                  error_x: { type: "data", array: payload.by_category.map((row) => row.std || 0), visible: true },
                }]}
                layout={{
                  autosize: true,
                  height: 300,
                  margin: { l: 170, r: 28, t: 12, b: 48 },
                  paper_bgcolor: "#101923",
                  plot_bgcolor: "#101923",
                  font: { color: "#dce5ee", size: 11 },
                  xaxis: { title: "Mean GER (%)", gridcolor: "#263541" },
                  yaxis: { autorange: "reversed", gridcolor: "#263541" },
                  showlegend: false,
                }}
                config={{ responsive: true, displayModeBar: false }}
                style={{ width: "100%", height: "300px" }}
              />
            ) : <EmptyState title="No category data" detail="No validated AISHE category observations match this selection." />}
            <p className="method-note">Source: AISHE {filters.reportEdition}, academic year {filters.academicYear}. Error bars show mean ± 1 standard deviation, not confidence intervals. Education enrolment does not directly measure employment, skill demand or employability. No measured or estimated skill-gap index is published from these unlinked sources.</p>
          </section>
          <section className="statistical-section">
            <div className="card-header">
              <div>
                <span className="card-kicker">Skill-gap measurement readiness</span>
                <h2>Supply indicators versus missing demand evidence</h2>
              </div>
            </div>
            <div className="kpi-grid">
              <KpiCard
                title="Measured skill gaps"
                value={metadata?.skill_gap?.measured_available ? "Available" : "Unavailable"}
                detail="Requires linked official skill supply and demand"
              />
              <KpiCard
                title="Estimated supply proxy"
                value={metadata?.skill_gap?.estimated_proxy_available ? "Available" : "Unavailable"}
                detail="Requires qualification counts and employment counts"
              />
              <KpiCard
                title="Persisted gap rows"
                value={metadata?.skill_gap?.persisted_observations ?? 0}
                detail="skill_gap_observations records"
              />
              <KpiCard
                title="Supply granularity"
                value="Category only"
                detail="No discipline or graduation counts loaded"
              />
            </div>
            <p className="method-note">
              {metadata?.skill_gap?.reason ||
                "Measured skill gaps and validated supply-to-employment proxies remain unavailable without compatible qualification counts and employer demand data."}
            </p>
            <div className="chart-grid">
              <div className="comparison-metrics">
                <div><span>Available education supply</span><strong>{(metadata?.skill_gap?.available_supply_indicators || ["AISHE GER (%)", "AISHE GPI (ratio)"]).join(", ")}</strong></div>
              </div>
              <div className="comparison-metrics">
                {(metadata?.skill_gap?.missing_requirements || []).map((item) => (
                  <div key={item}><span>Missing requirement</span><strong>{item}</strong></div>
                ))}
              </div>
            </div>
          </section>
        </>
      ) : active === "Employment Trends" ? (
        <>
          {metadata?.workforce?.available && (
            <WorkforceEstimatePanel
              payload={workforcePayload}
              filters={workforceFilters}
              loading={workforceLoading}
              error={workforceError}
              onExport={exportWorkforce}
            />
          )}
          <section className="chart-card">
            <div className="card-header"><div><span className="card-kicker">Education indicator history</span><h2>GER time series — not employment trends</h2></div></div>
            {payload?.time_series?.length ? (
              <Plot
              data={[{
                x: payload.time_series.map((row) => row.academic_year),
                y: payload.time_series.map((row) => row.mean),
                type: "scatter",
                mode: "lines+markers",
                name: "GER",
                line: { color: "#44b89a", width: 2 },
                error_y: { type: "data", array: payload.time_series.map((row) => row.std || 0), visible: false },
              }]}
              layout={{
                autosize: true,
                height: 350,
                margin: { l: 56, r: 24, t: 12, b: 56 },
                paper_bgcolor: "#101923",
                plot_bgcolor: "#101923",
                font: { color: "#dce5ee", size: 11 },
                xaxis: { title: "Academic year", gridcolor: "#263541" },
                yaxis: { title: "Mean GER (%)", gridcolor: "#263541" },
                showlegend: false,
              }}
              config={{ responsive: true, displayModeBar: false }}
              style={{ width: "100%", height: "350px" }}
              />
            ) : <EmptyState title="No comparable time series" detail="Select a report edition with compatible AISHE periods." />}
            <p className="method-note">Source: AISHE {filters.reportEdition}, category {filters.category}. Points show mean state/UT GER by academic year. They describe higher-education enrolment, not employment, unemployment or labour-force trends. The source does not support seasonal decomposition.</p>
            <p className="method-note">PLFS currently contributes 2025 state/UT published estimates, not a validated historical series; no workforce forecasting is offered.</p>
          </section>
        </>
      ) : active === "Data Quality" ? (
        <>
          <div className="kpi-grid">
            <KpiCard title="Official sources" value={payload?.sources?.length ?? 0} detail="Registered source metadata" />
            <KpiCard title="Import runs" value={payload?.imports?.length ?? 0} detail="Database ingestion history" />
            <KpiCard title="Workforce observations" value={metadata?.workforce?.observation_count ?? 0} detail={metadata?.workforce?.available ? "PLFS published aggregate rows" : "No PLFS aggregate rows loaded"} />
            <KpiCard title="Survey design" value={metadata?.survey_design?.metadata_documented ? "Documented" : "Unavailable"} detail={metadata?.survey_design?.microdata_loaded ? "Microdata fields loaded" : "Microdata not loaded"} />
          </div>
          <section className="chart-card">
            <div className="card-header"><div><span className="card-kicker">Acquisition lineage</span><h2>Dataset imports and quality status</h2></div><button type="button" className="action-button" disabled={!payload?.imports?.length} onClick={exportImports}>Export import CSV</button></div>
            {payload?.imports?.length ? (
              <div className="table-scroll">
                <table>
                  <thead><tr><th>Dataset</th><th>Status</th><th>Validation</th><th>Rows</th><th>Inserted</th><th>Rejected</th><th>SHA-256</th></tr></thead>
                  <tbody>
                    {payload.imports.map((item) => (
                      <tr key={item.id}>
                        <td>{item.dataset_key}</td><td>{item.import_status}</td><td>{item.validation_status}</td>
                        <td>{item.record_count}</td><td>{item.inserted_count}</td><td>{item.rejected_count}</td>
                        <td title={item.sha256}>{item.sha256.slice(0, 12)}…</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : <EmptyState title="No import history" detail="No completed dataset import records are present." />}
            <div className="source-list">
              {(payload?.sources || []).map((source) => (
                <div className="source-row" key={source.id}>
                  <span>{source.name} — {source.publisher}</span>
                  <a href={source.source_url} target="_blank" rel="noreferrer">Registry: {source.status}</a>
                </div>
              ))}
            </div>
            <p className="method-note">Registry status describes source verification. AISHE education files and the PLFS published report are separately recorded in the import lineage above. PLFS microdata were not acquired; survey-design fields are documented in official source materials but are not present in the imported aggregate rows.</p>
            {formatImportRejectionSummary(payload?.imports).length > 0 && (
              <div className="comparison-metrics">
                {formatImportRejectionSummary(payload?.imports).map((item) => (
                  <div key={item.id}>
                    <span>{item.datasetKey} ({item.validationStatus})</span>
                    <strong>
                      Inserted {item.insertedCount} · Rejected {item.rejectedCount}
                      {item.breakdown ? ` (${item.breakdown})` : ""}
                    </strong>
                  </div>
                ))}
              </div>
            )}
            <p className="method-note">Rejected or missing source rows are excluded from analytical computations rather than imputed as zero; AISHE geography variants remain unreconciled with Warning quality status.</p>
          </section>
        </>
      ) : null}
    </div>
  );
}

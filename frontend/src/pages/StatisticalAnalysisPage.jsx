import { useEffect, useMemo, useState } from "react";
import Plot from "../components/LazyPlot";
import EmptyState from "../components/EmptyState";
import KpiCard from "../components/KpiCard";
import {
  getEducationAssociations,
  getEducationDistribution,
  getEducationGenderComparison,
  getEducationStatistics,
  getHypothesisCatalogue,
  getStatisticsMetadata,
  getWorkforceClusters,
  getWorkforceComparison,
  getWorkforceEda,
  getWorkforceRelationships,
  runHypothesisTest,
} from "../services/api";
import {
  isEducationFilterReady,
  reconcileEducationFilters,
} from "../utils/filters";
import { downloadCsv } from "../services/exports";

function number(value, digits = 3) {
  return Number.isFinite(value) ? value.toFixed(digits) : "Unavailable";
}

function pValue(value) {
  if (!Number.isFinite(value)) return "Unavailable";
  return value < 0.001 ? "<0.001" : value.toFixed(4);
}

function decisionLabel(decision) {
  if (decision?.startsWith("reject_null")) return "Reject H0 under this model";
  if (decision?.startsWith("fail_to_reject")) return "Do not reject H0 under this model";
  return decision || "Not testable";
}

function WorkforceDistributionPanel({ metadata }) {
  const [filters, setFilters] = useState({
    indicator: "lfpr",
    ageGroup: "all ages",
    ruralUrban: "all",
    gender: "person",
  });
  const [payload, setPayload] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!metadata?.workforce?.available) {
      setPayload(null);
      setLoading(false);
      return undefined;
    }
    let active = true;
    setLoading(true);
    setError("");
    getWorkforceEda({
      indicator: filters.indicator,
      period: metadata.workforce.reference_periods?.[0] || "2025",
      ageGroup: filters.ageGroup,
      ruralUrban: filters.ruralUrban,
      gender: filters.gender,
      geographyLevel: "state_or_ut",
    })
      .then((result) => {
        if (active) setPayload(result);
      })
      .catch((requestError) => {
        if (active) {
          setPayload(null);
          setError(requestError.message);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filters, metadata]);

  const dimensions = metadata?.workforce?.dimensions || {};
  const records = payload?.records || [];
  const summary = payload?.summary;
  return (
    <section className="chart-card">
      <div className="card-header">
        <div>
          <span className="card-kicker">Published PLFS aggregates</span>
          <h2>State/UT rate distribution · {payload?.reference_period || "2025"}</h2>
        </div>
      </div>
      {!metadata ? (
        <div className="page-state">Loading workforce data availability…</div>
      ) : !metadata.workforce?.available ? (
        <EmptyState title="No published PLFS aggregate observations" detail="Workforce statistics are not calculated from AISHE education data." />
      ) : (
        <>
          <div className="filters-row">
            <label className="filter-field">
              Indicator
              <select value={filters.indicator} onChange={(event) => setFilters((current) => ({ ...current, indicator: event.target.value }))}>
                <option value="lfpr">LFPR</option>
                <option value="wpr">WPR</option>
                <option value="unemployment_rate">Unemployment rate</option>
              </select>
            </label>
            <label className="filter-field">
              Age group
              <select value={filters.ageGroup} onChange={(event) => setFilters((current) => ({ ...current, ageGroup: event.target.value }))}>
                {(dimensions.age_groups || []).map((age) => <option key={age} value={age}>{age}</option>)}
              </select>
            </label>
            <label className="filter-field">
              Area
              <select value={filters.ruralUrban} onChange={(event) => setFilters((current) => ({ ...current, ruralUrban: event.target.value }))}>
                {(dimensions.rural_urban || []).map((area) => <option key={area} value={area}>{area}</option>)}
              </select>
            </label>
            <label className="filter-field">
              Gender
              <select value={filters.gender} onChange={(event) => setFilters((current) => ({ ...current, gender: event.target.value }))}>
                {(dimensions.genders || []).map((gender) => <option key={gender} value={gender}>{gender}</option>)}
              </select>
            </label>
          </div>
          {loading ? (
            <div className="page-state">Loading PLFS descriptive statistics…</div>
          ) : error ? (
            <div className="page-state error-state"><strong>PLFS statistics unavailable</strong><span>{error}</span></div>
          ) : summary?.count ? (
            <>
              <div className="kpi-grid">
                <KpiCard title="State/UT estimates" value={summary.count} detail="Valid published aggregate rates" />
                <KpiCard title="Unweighted mean" value={number(summary.mean, 2)} detail="Across observed state/UT values" />
                <KpiCard title="Median" value={number(summary.median, 2)} detail="Percent" />
                <KpiCard title="Standard deviation" value={number(summary.standard_deviation, 2)} detail={`Range ${number(summary.range, 2)} percentage points`} />
                <KpiCard title="IQR flags" value={payload.outliers?.outlier_count ?? 0} detail="Investigate; never auto-removed" />
              </div>
              <Plot
                data={[{
                  x: records.map((row) => row.value),
                  type: "histogram",
                  marker: { color: "#44b89a" },
                  nbinsx: 12,
                  hovertemplate: "Rate: %{x:.2f}%<br>State/UT count: %{y}<extra></extra>",
                }]}
                layout={{
                  autosize: true,
                  height: 280,
                  margin: { l: 56, r: 24, t: 12, b: 48 },
                  paper_bgcolor: "#101923",
                  plot_bgcolor: "#101923",
                  font: { color: "#dce5ee", size: 11 },
                  xaxis: { title: `${payload.indicator_label} (%)`, gridcolor: "#263541" },
                  yaxis: { title: "State/UT count", gridcolor: "#263541" },
                  showlegend: false,
                }}
                config={{ responsive: true, displayModeBar: false }}
                style={{ width: "100%", height: "280px" }}
              />
              <p className="method-note">
                Source: <a href={payload.source_url} target="_blank" rel="noreferrer">{payload.source}</a>;
                reference period {payload.reference_period}. {payload.summary_scope} The unweighted state/UT mean is descriptive,
                not an All India population estimate. The separately published All India
                estimate should be used for national values. No sample sizes or
                design-adjusted uncertainty are available in these rows.
              </p>
              <details>
                <summary>Outlier screening and regional ranks</summary>
                <p className="method-note">
                  {payload.outliers?.method}: bounds {number(payload.outliers?.lower_bound, 2)} to{" "}
                  {number(payload.outliers?.upper_bound, 2)}; {payload.outliers?.outlier_count ?? 0} flagged.
                  {payload.outliers?.interpretation} {payload.ranking_scope}
                </p>
                {payload.outliers?.outliers?.length > 0 && (
                  <ul>
                    {payload.outliers.outliers.map((item) => (
                      <li key={item.geography}>{item.geography}: {number(item.value, 2)}% ({item.direction} the IQR bound)</li>
                    ))}
                  </ul>
                )}
              </details>
            </>
          ) : <EmptyState title="No published estimates for these filters" detail="Change the selected workforce dimensions." />}
        </>
      )}
    </section>
  );
}

function WorkforceComparisonPanel({ metadata }) {
  const dimensions = metadata?.workforce?.dimensions || {};
  const [filters, setFilters] = useState({
    dimension: "gender",
    firstGroup: "male",
    secondGroup: "female",
    indicator: "lfpr",
    ageGroup: "all ages",
    ruralUrban: "all",
    gender: "person",
  });
  const [payload, setPayload] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const groupOptions = useMemo(() => {
    const map = {
      gender: dimensions.genders || [],
      rural_urban: dimensions.rural_urban || [],
      age_group: dimensions.age_groups || [],
    };
    return map[filters.dimension] || [];
  }, [dimensions.age_groups, dimensions.genders, dimensions.rural_urban, filters.dimension]);

  useEffect(() => {
    const preferred = {
      gender: ["male", "female"],
      rural_urban: ["rural", "urban"],
      age_group: ["15-29 years", "15-59 years"],
    }[filters.dimension];
    if (
      groupOptions.length >= 2 &&
      (!groupOptions.includes(filters.firstGroup) ||
        !groupOptions.includes(filters.secondGroup) ||
        filters.firstGroup === filters.secondGroup)
    ) {
      const firstGroup = groupOptions.includes(preferred[0])
        ? preferred[0]
        : groupOptions[0];
      const secondGroup = groupOptions.includes(preferred[1])
        ? preferred[1]
        : groupOptions.find((item) => item !== firstGroup);
      setFilters((current) => ({ ...current, firstGroup, secondGroup }));
    }
  }, [filters.dimension, filters.firstGroup, filters.secondGroup, groupOptions]);

  useEffect(() => {
    if (!metadata?.workforce?.available || !groupOptions.includes(filters.firstGroup) || !groupOptions.includes(filters.secondGroup)) {
      setPayload(null);
      setLoading(false);
      return undefined;
    }
    let active = true;
    setLoading(true);
    setError("");
    getWorkforceComparison({
      ...filters,
      period: metadata.workforce.reference_periods?.[0] || "2025",
    })
      .then((result) => {
        if (active) setPayload(result);
      })
      .catch((requestError) => {
        if (active) {
          setPayload(null);
          setError(requestError.message);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filters, groupOptions, metadata]);

  const comparisonRows = [...(payload?.records || [])]
    .filter((row) => row.difference_percentage_points != null)
    .sort((first, second) => first.difference_percentage_points - second.difference_percentage_points);
  const groupNames = {
    gender: "gender",
    rural_urban: "area",
    age_group: "age group",
  };

  if (!metadata?.workforce?.available) {
    return <EmptyState title="No published workforce group comparisons" detail="The comparison panel requires validated PLFS aggregate observations." />;
  }

  return (
    <section className="chart-card">
      <div className="card-header">
        <div>
          <span className="card-kicker">Matched regional differences</span>
          <h2>PLFS group comparison · {payload?.reference_period || "2025"}</h2>
        </div>
      </div>
      <div className="filters-row">
        <label className="filter-field">
          Indicator
          <select value={filters.indicator} onChange={(event) => setFilters((current) => ({ ...current, indicator: event.target.value }))}>
            <option value="lfpr">LFPR</option>
            <option value="wpr">WPR</option>
            <option value="unemployment_rate">Unemployment rate</option>
          </select>
        </label>
        <label className="filter-field">
          Compare by
          <select
            value={filters.dimension}
            onChange={(event) => {
              const dimension = event.target.value;
              const defaults = {
                gender: ["male", "female"],
                rural_urban: ["rural", "urban"],
                age_group: ["15-29 years", "15-59 years"],
              }[dimension];
              setFilters((current) => ({ ...current, dimension, firstGroup: defaults[0], secondGroup: defaults[1] }));
            }}
          >
            <option value="gender">Gender</option>
            <option value="rural_urban">Rural / urban</option>
            <option value="age_group">Age group</option>
          </select>
        </label>
        {[["First group", "firstGroup"], ["Second group", "secondGroup"]].map(([label, key]) => (
          <label className="filter-field" key={key}>
            {label}
            <select value={filters[key]} onChange={(event) => setFilters((current) => ({ ...current, [key]: event.target.value }))}>
              {groupOptions.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </label>
        ))}
        {filters.dimension !== "age_group" && (
          <label className="filter-field">
            Age group
            <select value={filters.ageGroup} onChange={(event) => setFilters((current) => ({ ...current, ageGroup: event.target.value }))}>
              {(dimensions.age_groups || []).map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </label>
        )}
        {filters.dimension !== "rural_urban" && (
          <label className="filter-field">
            Area
            <select value={filters.ruralUrban} onChange={(event) => setFilters((current) => ({ ...current, ruralUrban: event.target.value }))}>
              {(dimensions.rural_urban || []).map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </label>
        )}
        {filters.dimension !== "gender" && (
          <label className="filter-field">
            Gender
            <select value={filters.gender} onChange={(event) => setFilters((current) => ({ ...current, gender: event.target.value }))}>
              {(dimensions.genders || []).map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </label>
        )}
      </div>
      {loading ? (
        <div className="page-state">Loading matched PLFS group comparisons…</div>
      ) : error ? (
        <div className="page-state error-state"><strong>Comparison unavailable</strong><span>{error}</span></div>
      ) : payload?.summary?.count ? (
        <>
          <div className="kpi-grid">
            <KpiCard title="Complete matched geographies" value={payload.matched_geographies} detail={`${filters.dimension.replaceAll("_", " ")} pairs`} />
            <KpiCard title="Mean difference" value={number(payload.summary.mean, 2)} detail="Percentage points; first minus second" />
            <KpiCard title="Median difference" value={number(payload.summary.median, 2)} detail="Percentage points" />
            <KpiCard title="Unmatched geographies" value={payload.unmatched_geographies} detail="No paired row; retained in response" />
          </div>
          <Plot
            data={[{
              x: comparisonRows.map((row) => row.difference_percentage_points),
              y: comparisonRows.map((row) => row.geography),
              type: "bar",
              orientation: "h",
              marker: { color: comparisonRows.map((row) => row.difference_percentage_points >= 0 ? "#44b89a" : "#e67e65") },
              hovertemplate: `%{y}<br>${payload.groups.first} − ${payload.groups.second}: %{x:.2f} pp<extra></extra>`,
            }]}
            layout={{
              autosize: true, height: Math.max(300, comparisonRows.length * 22),
              margin: { l: 170, r: 24, t: 12, b: 48 },
              paper_bgcolor: "#101923", plot_bgcolor: "#101923",
              font: { color: "#dce5ee", size: 11 },
              xaxis: { title: "Difference (percentage points)", zeroline: true, zerolinecolor: "#8293a1", gridcolor: "#263541" },
              yaxis: { autorange: "reversed", gridcolor: "#263541" },
              showlegend: false,
            }}
            config={{ responsive: true, displayModeBar: false }}
            style={{ width: "100%", height: `${Math.max(300, comparisonRows.length * 22)}px` }}
          />
          <p className="method-note">
            Source: <a href={payload.source_url} target="_blank" rel="noreferrer">{payload.source}</a>;
            {` ${payload.reference_period}. `}Positive values indicate a higher published {filters.indicator.toUpperCase()} for the first {groupNames[filters.dimension]} group. These are matched state/UT aggregate differences, not respondent-level estimates; no p-values, confidence intervals or survey-design inference are available.
          </p>
        </>
      ) : (
        <EmptyState title="No complete matched comparisons" detail="The selected groups do not have valid paired observations for these dimensions." />
      )}
    </section>
  );
}

function WorkforceRelationshipsPanel({ metadata }) {
  const dimensions = metadata?.workforce?.dimensions || {};
  const [filters, setFilters] = useState({
    ageGroup: "all ages",
    ruralUrban: "all",
    gender: "person",
  });
  const [payload, setPayload] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!metadata?.workforce?.available) return undefined;
    let active = true;
    setLoading(true);
    setError("");
    getWorkforceRelationships({
      period: metadata.workforce.reference_periods?.[0] || "2025",
      ...filters,
    })
      .then((result) => {
        if (active) setPayload(result);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filters, metadata]);

  const indicators = ["lfpr", "wpr", "unemployment_rate"];
  const correlations = payload?.correlations?.pearson;
  return (
    <section className="chart-card">
      <div className="card-header"><div><span className="card-kicker">Exploratory association</span><h2>PLFS indicator correlations</h2></div></div>
      <div className="filters-row">
        <label className="filter-field">
          Age group
          <select value={filters.ageGroup} onChange={(event) => setFilters((current) => ({ ...current, ageGroup: event.target.value }))}>
            {(dimensions.age_groups || []).map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <label className="filter-field">
          Area
          <select value={filters.ruralUrban} onChange={(event) => setFilters((current) => ({ ...current, ruralUrban: event.target.value }))}>
            {(dimensions.rural_urban || []).map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <label className="filter-field">
          Gender
          <select value={filters.gender} onChange={(event) => setFilters((current) => ({ ...current, gender: event.target.value }))}>
            {(dimensions.genders || []).map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
      </div>
      {loading ? (
        <div className="page-state">Loading matched regional correlations…</div>
      ) : error ? (
        <div className="page-state error-state"><strong>Correlations unavailable</strong><span>{error}</span></div>
      ) : correlations ? (
        <>
          <Plot
            data={[{
              z: indicators.map((row) => indicators.map((column) => correlations[row][column])),
              x: indicators.map((item) => item.toUpperCase()),
              y: indicators.map((item) => item.toUpperCase()),
              type: "heatmap",
              zmin: -1,
              zmax: 1,
              colorscale: "RdBu",
              reversescale: true,
              texttemplate: "%{z:.2f}",
              hovertemplate: "%{y} / %{x}: %{z:.3f}<extra></extra>",
            }]}
            layout={{
              autosize: true, height: 320,
              margin: { l: 100, r: 24, t: 12, b: 48 },
              paper_bgcolor: "#101923", plot_bgcolor: "#101923",
              font: { color: "#dce5ee", size: 11 },
            }}
            config={{ responsive: true, displayModeBar: false }}
            style={{ width: "100%", height: "320px" }}
          />
          <p className="method-note">
            Source: <a href={payload.source_url} target="_blank" rel="noreferrer">{payload.source}</a>;
            {` Pearson correlations across ${payload.complete_geographies} complete state/UT aggregates; reference period ${payload.reference_period}. `}
            No p-values are reported. LFPR, WPR and unemployment rates are definitionally related, so these descriptive correlations are not independent evidence, individual-level associations or causal effects. Survey-design uncertainty is unavailable.
          </p>
        </>
      ) : (
        <EmptyState title="Correlation matrix unavailable" detail="At least two complete matched state/UT records are required." />
      )}
    </section>
  );
}

function WorkforceClustersPanel({ metadata }) {
  const dimensions = metadata?.workforce?.dimensions || {};
  const [filters, setFilters] = useState({
    ageGroup: "all ages",
    ruralUrban: "all",
    gender: "person",
  });
  const [clusterCount, setClusterCount] = useState(3);
  const [payload, setPayload] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!metadata?.workforce?.available) return undefined;
    let active = true;
    setLoading(true);
    setError("");
    getWorkforceClusters({
      period: metadata.workforce.reference_periods?.[0] || "2025",
      ...filters,
      clusterCount,
    })
      .then((result) => {
        if (active) setPayload(result);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [clusterCount, filters, metadata]);

  const assignments = payload?.assignments || [];
  const clusterIds = [...new Set(assignments.map((row) => row.cluster))].sort((a, b) => a - b);
  const colors = ["#44b89a", "#e7a65a", "#8b83df", "#e67e65", "#68a7d8", "#c06ba4"];
  return (
    <section className="chart-card">
      <div className="card-header">
        <div><span className="card-kicker">Exploratory machine learning</span><h2>Regional workforce clusters</h2></div>
        <label className="filter-field">
          Clusters
          <select value={clusterCount} onChange={(event) => setClusterCount(Number(event.target.value))}>
            {[2, 3, 4, 5, 6].map((count) => <option key={count} value={count}>{count}</option>)}
          </select>
        </label>
      </div>
      <div className="filters-row">
        <label className="filter-field">
          Age group
          <select value={filters.ageGroup} onChange={(event) => setFilters((current) => ({ ...current, ageGroup: event.target.value }))}>
            {(dimensions.age_groups || []).map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <label className="filter-field">
          Area
          <select value={filters.ruralUrban} onChange={(event) => setFilters((current) => ({ ...current, ruralUrban: event.target.value }))}>
            {(dimensions.rural_urban || []).map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <label className="filter-field">
          Gender
          <select value={filters.gender} onChange={(event) => setFilters((current) => ({ ...current, gender: event.target.value }))}>
            {(dimensions.genders || []).map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
      </div>
      {loading ? (
        <div className="page-state">Clustering published state/UT estimates…</div>
      ) : error ? (
        <div className="page-state error-state"><strong>Regional clustering unavailable</strong><span>{error}</span></div>
      ) : payload?.assignments?.length ? (
        <>
          <div className="kpi-grid">
            <KpiCard title="Silhouette score" value={number(payload.silhouette_score, 3)} detail={`${payload.complete_geographies} state/UTs; k = ${payload.cluster_count}`} />
            <KpiCard title="Davies-Bouldin index" value={number(payload.davies_bouldin_score, 3)} detail="Lower indicates tighter separation" />
            <KpiCard title="Calinski-Harabasz index" value={number(payload.calinski_harabasz_score, 2)} detail="Higher indicates denser, well-separated clusters" />
          </div>
          <div style={{ marginBottom: "12px" }}>
            <button
              type="button"
              className="action-button"
              onClick={() =>
                downloadCsv(
                  "econexa-plfs-2025-clusters.csv",
                  assignments.map((row) => ({
                    reference_period: payload.reference_period,
                    cluster: row.cluster + 1,
                    region: row.region,
                    lfpr: row.lfpr,
                    wpr: row.wpr,
                    unemployment_rate: row.unemployment_rate,
                    silhouette_score: payload.silhouette_score,
                    davies_bouldin_score: payload.davies_bouldin_score,
                    calinski_harabasz_score: payload.calinski_harabasz_score,
                    filters: JSON.stringify(payload.filters),
                    source: payload.source,
                  })),
                )
              }
            >
              Export clusters CSV
            </button>
          </div>
          <Plot
            data={clusterIds.map((cluster, index) => {
              const rows = assignments.filter((item) => item.cluster === cluster);
              return {
                x: rows.map((row) => row.lfpr),
                y: rows.map((row) => row.wpr),
                customdata: rows.map((row) => row.unemployment_rate),
                text: rows.map((row) => row.region),
                name: `Cluster ${cluster + 1}`,
                type: "scatter",
                mode: "markers",
                marker: { color: colors[index % colors.length], size: 10 },
                hovertemplate: "%{text}<br>LFPR %{x:.2f}%<br>WPR %{y:.2f}%<br>Unemployment %{customdata:.2f}%<extra></extra>",
              };
            })}
            layout={{
              autosize: true, height: 340,
              margin: { l: 64, r: 24, t: 12, b: 52 },
              paper_bgcolor: "#101923", plot_bgcolor: "#101923",
              font: { color: "#dce5ee", size: 11 },
              xaxis: { title: "LFPR (%)", gridcolor: "#263541" },
              yaxis: { title: "WPR (%)", gridcolor: "#263541" },
              legend: { orientation: "h" },
            }}
            config={{ responsive: true, displayModeBar: false }}
            style={{ width: "100%", height: "340px" }}
          />
          {payload.cluster_profiles?.length > 0 && (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Cluster</th>
                    <th>State/UTs</th>
                    <th>Mean LFPR (%)</th>
                    <th>Mean WPR (%)</th>
                    <th>Mean Unemployment (%)</th>
                  </tr>
                </thead>
                <tbody>
                  {payload.cluster_profiles.map((profile) => (
                    <tr key={profile.cluster}>
                      <td>Cluster {profile.cluster + 1}</td>
                      <td>{profile.geography_count}</td>
                      <td>{number(profile.mean_lfpr, 2)}</td>
                      <td>{number(profile.mean_wpr, 2)}</td>
                      <td>{number(profile.mean_unemployment_rate, 2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="method-note">
            Source: <a href={payload.source_url} target="_blank" rel="noreferrer">{payload.source}</a>;
            {` ${payload.reference_period}. `}K-means uses standardized LFPR, WPR and unemployment-rate values. Clusters describe exploratory similarity only; labels are arbitrary, not rankings or causal groups. Only one reference year is available, so temporal stability cannot be validated. {payload.limitations?.[1]}
          </p>
        </>
      ) : (
        <EmptyState title="No complete data for clustering" detail="The selected clustering configuration has insufficient complete published estimates." />
      )}
    </section>
  );
}

export default function StatisticalAnalysisPage() {
  const [metadata, setMetadata] = useState(null);
  const [metadataLoading, setMetadataLoading] = useState(true);
  const [metadataError, setMetadataError] = useState("");
  const [hypotheses, setHypotheses] = useState([]);
  const [filters, setFilters] = useState({
    reportEdition: "aishe-2023-24",
    academicYear: "2023-24",
    category: "All",
    gender: "Both",
    indicator: "ger",
  });
  const [summary, setSummary] = useState(null);
  const [distribution, setDistribution] = useState(null);
  const [association, setAssociation] = useState(null);
  const [associationLoading, setAssociationLoading] = useState(true);
  const [associationError, setAssociationError] = useState("");
  const [testResult, setTestResult] = useState(null);
  const [hypothesisId, setHypothesisId] = useState("ger_gender_difference");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setMetadataLoading(true);
    setMetadataError("");
    Promise.all([getStatisticsMetadata(), getHypothesisCatalogue()])
      .then(([metadataResult, catalogueResult]) => {
        if (!active) return;
        setMetadata(metadataResult);
        setHypotheses(catalogueResult.hypotheses || []);
      })
      .catch((requestError) => {
        if (active) {
          setMetadataError(requestError.message);
          setLoading(false);
        }
      })
      .finally(() => {
        if (active) setMetadataLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!metadata) return;
    setFilters((current) => {
      const reconciled = reconcileEducationFilters(current, metadata);
      if (
        reconciled.reportEdition === current.reportEdition &&
        reconciled.academicYear === current.academicYear &&
        reconciled.category === current.category &&
        reconciled.gender === current.gender
      ) {
        return current;
      }
      return reconciled;
    });
  }, [metadata]);

  useEffect(() => {
    if (!metadata) return undefined;
    if (!metadata.education?.report_editions?.length) {
      setSummary(null);
      setDistribution(null);
      setTestResult(null);
      setLoading(false);
      return undefined;
    }
    if (!isEducationFilterReady(filters, metadata)) return undefined;
    let active = true;
    setLoading(true);
    setError("");
    const selectedHypothesis = hypotheses.find((item) => item.id === hypothesisId);
    const summaryRequest = Promise.all([
      getEducationStatistics(filters),
      getEducationDistribution(filters),
    ]);
    let testRequest;
    if (!selectedHypothesis?.available) {
      testRequest = Promise.resolve(null);
    } else if (hypothesisId === "ger_gender_difference") {
      testRequest = getEducationGenderComparison({ ...filters, indicator: "ger" });
    } else {
      testRequest = runHypothesisTest(hypothesisId, filters);
    }
    Promise.all([summaryRequest, testRequest])
      .then(([[summaryResult, distributionResult], testResultValue]) => {
        if (!active) return;
        setSummary(summaryResult);
        setDistribution(distributionResult);
        setTestResult(testResultValue);
      })
      .catch((requestError) => {
        if (active) {
          setSummary(null);
          setDistribution(null);
          setTestResult(null);
          setError(requestError.message);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filters, hypothesisId, hypotheses, metadata]);

  useEffect(() => {
    if (!metadata) return undefined;
    if (!metadata.education?.report_editions?.length) {
      setAssociation(null);
      setAssociationLoading(false);
      return undefined;
    }
    if (!isEducationFilterReady(filters, metadata)) return undefined;
    let active = true;
    setAssociationLoading(true);
    setAssociationError("");
    getEducationAssociations({
      reportEdition: filters.reportEdition,
      academicYear: filters.academicYear,
      category: filters.category,
      geographyLevel: "state_or_ut",
    })
      .then((result) => {
        if (active) setAssociation(result);
      })
      .catch((requestError) => {
        if (active) {
          setAssociation(null);
          setAssociationError(requestError.message);
        }
      })
      .finally(() => {
        if (active) setAssociationLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filters.academicYear, filters.category, filters.reportEdition, metadata]);

  const editions = metadata?.education?.report_editions || [];
  const selectedEdition = editions.find((item) => item.id === filters.reportEdition);
  const selectedHypothesis = hypotheses.find((item) => item.id === hypothesisId);

  if (metadataLoading) {
    return <div className="page-state">Loading statistical analysis metadata…</div>;
  }

  if (metadataError) {
    return (
      <div className="page-state error-state">
        <strong>Unable to connect to ECONEXA API</strong>
        <span>{metadataError}</span>
      </div>
    );
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Descriptive and inferential analysis</span>
          <h1>Statistical analysis</h1>
        </div>
        <button type="button" className="action-button" onClick={() => window.print()}>
          Print / Save PDF
        </button>
      </header>
      <p className="method-note module-limitations">
        AISHE higher-education analysis remains separate from PLFS workforce
        estimates. Published PLFS state/UT rate distributions are summarized
        below; unit-level microdata and survey-design fields are not loaded, so
        workforce hypothesis tests and design-adjusted inference are unavailable.
        PLFS group comparisons and correlations below are descriptive; clustering
        is an exploratory cross-section only.
      </p>
      <WorkforceDistributionPanel metadata={metadata} />
      <WorkforceComparisonPanel metadata={metadata} />
      <div className="chart-grid">
        <WorkforceRelationshipsPanel metadata={metadata} />
        <WorkforceClustersPanel metadata={metadata} />
      </div>
      <div className="filters-row">
        <label className="filter-field">
          Indicator
          <select
            value={filters.indicator}
            onChange={(event) =>
              setFilters((current) =>
                reconcileEducationFilters(
                  { ...current, indicator: event.target.value },
                  metadata,
                ),
              )
            }
          >
            <option value="ger">GER (%)</option>
            <option value="gpi">GPI (ratio)</option>
          </select>
        </label>
        <label className="filter-field">
          Report edition
          <select
            value={filters.reportEdition}
            onChange={(event) =>
              setFilters((current) =>
                reconcileEducationFilters(
                  { ...current, reportEdition: event.target.value },
                  metadata,
                ),
              )
            }
          >
            {editions.map((edition) => <option key={edition.id} value={edition.id}>{edition.id}</option>)}
          </select>
        </label>
        <label className="filter-field">
          Academic year
          <select
            value={filters.academicYear}
            onChange={(event) => setFilters((current) => ({ ...current, academicYear: event.target.value }))}
          >
            {(selectedEdition?.academic_years || []).map((year) => <option key={year} value={year}>{year}</option>)}
          </select>
        </label>
        <label className="filter-field">
          Category
          <select
            value={filters.category}
            onChange={(event) => setFilters((current) => ({ ...current, category: event.target.value }))}
          >
            {(selectedEdition?.categories || []).map((category) => <option key={category} value={category}>{category}</option>)}
          </select>
        </label>
        {filters.indicator === "ger" && (
          <label className="filter-field">
            Gender
            <select
              value={filters.gender}
              onChange={(event) => setFilters((current) => ({ ...current, gender: event.target.value }))}
            >
              {(selectedEdition?.genders || []).map((gender) => <option key={gender} value={gender}>{gender}</option>)}
            </select>
          </label>
        )}
      </div>

      {error ? (
        <div className="page-state error-state"><strong>Statistical analysis unavailable</strong><span>{error}</span></div>
      ) : loading ? (
        <div className="page-state">Loading statistical analysis…</div>
      ) : summary?.summary?.count ? (
        <>
          <div className="kpi-grid">
            <KpiCard title="Valid geographies" value={summary.summary.count} detail={`${filters.academicYear}; ${filters.reportEdition}`} />
            <KpiCard title={`Mean ${filters.indicator.toUpperCase()}`} value={summary.summary.mean?.toFixed(2)} detail={filters.indicator === "ger" ? "Percent" : "Ratio"} />
            <KpiCard title="Median / IQR" value={summary.summary.median?.toFixed(2)} detail={`IQR ${summary.summary.iqr?.toFixed(2) ?? "Unavailable"}`} />
            <KpiCard title="Standard deviation" value={summary.summary.standard_deviation?.toFixed(2) ?? "—"} detail={`n = ${summary.summary.count}`} />
          </div>
          <div className="chart-grid">
            <section className="chart-card">
              <div className="card-header"><div><span className="card-kicker">Distribution</span><h2>Geography-level indicator values</h2></div></div>
              {distribution?.histogram?.bins?.length ? (
                <Plot
                  data={[{
                    x: distribution.histogram.bins.map((bin) => (bin.start + bin.end) / 2),
                    y: distribution.histogram.bins.map((bin) => bin.count),
                    width: distribution.histogram.bins.map((bin) => bin.end - bin.start),
                    type: "bar",
                    marker: { color: "#44b89a" },
                    hovertemplate: "%{x:.2f}<br>Geographies: %{y}<extra></extra>",
                  }]}
                  layout={{
                    autosize: true, height: 280, margin: { l: 48, r: 16, t: 12, b: 48 },
                    paper_bgcolor: "#101923", plot_bgcolor: "#101923",
                    font: { color: "#dce5ee", size: 11 },
                    xaxis: { title: filters.indicator === "ger" ? "GER (%)" : "GPI (ratio)", gridcolor: "#263541" },
                    yaxis: { title: "Geographies", gridcolor: "#263541" }, bargap: 0.05,
                  }}
                  config={{ responsive: true, displayModeBar: false }}
                  style={{ width: "100%", height: "280px" }}
                />
              ) : <EmptyState title="Distribution unavailable" detail="No valid values are available for this filter." />}
            </section>
            <section className="chart-card">
              <div className="card-header"><div><span className="card-kicker">Research question</span><h2>Hypothesis test</h2></div></div>
              <label className="filter-field">
                Supported hypothesis
                <select value={hypothesisId} onChange={(event) => setHypothesisId(event.target.value)}>
                  {hypotheses.map((item) => (
                    <option key={item.id} value={item.id} disabled={!item.available}>
                      {item.label}{item.available ? "" : " (unavailable)"}
                    </option>
                  ))}
                </select>
              </label>
              <p className="method-note">{selectedHypothesis?.research_question}</p>
              <p className="method-note">Hypothesis tests use GER and the selected report edition, academic period and category; the indicator selector applies to descriptive summaries only.</p>
              {testResult ? (
                <>
                  <div className="comparison-metrics">
                    <div><span>Test</span><strong>{testResult.test || "Paired two-sided t-test"}</strong></div>
                    <div><span>Valid observations</span><strong>{testResult.matched_geographies ?? testResult.sample_size_complete_blocks ?? "Unavailable"}</strong></div>
                    <div><span>Statistic / df</span><strong>{number(testResult.test_statistic)} / {number(testResult.degrees_of_freedom, 2)}</strong></div>
                    <div><span>Raw p-value / α</span><strong>{pValue(testResult.p_value_raw ?? testResult.paired_t_p_value)} / {number(testResult.alpha ?? 0.05, 2)}</strong></div>
                    <div><span>Adjusted p-value</span><strong>{testResult.multiple_testing?.method ? `${testResult.multiple_testing.method} (pairwise contrasts; α=${number(testResult.alpha ?? 0.05, 2)})` : testResult.p_value_adjusted == null ? "Not applicable" : number(testResult.p_value_adjusted)}</strong></div>
                    <div><span>Effect size</span><strong>{testResult.cohen_dz != null ? `Cohen's dz ${number(testResult.cohen_dz)}` : testResult.kendalls_w != null ? `Kendall's W ${number(testResult.kendalls_w)}` : "Unavailable"}</strong></div>
                    <div><span>Decision</span><strong>{decisionLabel(testResult.model_decision)}</strong></div>
                  </div>
                  {testResult.confidence_interval && (
                    <p className="method-note">
                      {(testResult.confidence_interval.confidence_level * 100).toFixed(0)}% interval:{" "}
                      {number(testResult.confidence_interval.lower)} to{" "}
                      {number(testResult.confidence_interval.upper)}
                      {testResult.unit ? ` ${testResult.unit}` : ""}
                      {testResult.confidence_interval_note ? ` — ${testResult.confidence_interval_note}` : ""}
                    </p>
                  )}
                  {testResult.pairwise_results?.length > 0 && (
                    <div className="table-scroll">
                      <table>
                        <thead>
                          <tr><th>Contrast</th><th>Matched n</th><th>Median difference (pp)</th><th>Median interval</th><th>Raw p</th><th>Holm-adjusted p</th><th>Rank effect</th></tr>
                        </thead>
                        <tbody>
                          {testResult.pairwise_results.map((item) => (
                            <tr key={`${item.first_group}-${item.second_group}`}>
                              <td>{item.first_group} − {item.second_group}</td>
                              <td>{item.sample_size}</td>
                              <td>{number(item.median_difference, 2)}</td>
                              <td>{item.confidence_interval?.lower == null ? "Unavailable" : `${number(item.confidence_interval.lower, 2)} to ${number(item.confidence_interval.upper, 2)}`}</td>
                              <td>{pValue(item.p_value_raw)}</td>
                              <td>{pValue(item.p_value_adjusted)}</td>
                              <td>{number(item.rank_biserial)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                  <p className="method-note">H0: {testResult.null_hypothesis}<br />H1: {testResult.alternative_hypothesis}</p>
                  <p className="method-note">{testResult.interpretation}</p>
                  {testResult.assumption_checks && (
                    <details>
                      <summary>Assumptions and diagnostics</summary>
                      <ul>
                        {Object.entries(testResult.assumption_checks).map(([name, check]) => (
                          <li key={name}><strong>{name.replaceAll("_", " ")}: {check.status}</strong>{check.reason ? ` — ${check.reason}` : ""}{check.p_value != null ? ` (diagnostic p=${number(check.p_value)})` : ""}</li>
                        ))}
                      </ul>
                    </details>
                  )}
                  <p className="method-note">AISHE geography aggregates only; comparisons are exploratory, not survey-adjusted, causal or nationally representative. Statistical significance does not establish practical importance. Corrections apply only to the reported family of tests, not separate requests.</p>
                </>
              ) : <EmptyState title="No testable observations" detail={selectedHypothesis?.limitations || "The selected hypothesis is unavailable for currently loaded data."} />}
            </section>
          </div>
          <section className="statistical-section">
            <div className="card-header">
              <div><span className="card-kicker">Exploratory association</span><h2>Matched GER / GPI geographies</h2></div>
            </div>
            {associationError ? (
              <div className="page-state error-state"><strong>Association analysis unavailable</strong><span>{associationError}</span></div>
            ) : associationLoading ? (
              <div className="page-state">Loading matched association analysis…</div>
            ) : association?.sample_size ? (
              <>
                <div className="comparison-metrics">
                  <div><span>Matched geographies</span><strong>{association.matched_geographies}</strong></div>
                  <div><span>Pearson r / raw p</span><strong>{number(association.correlations.pearson.coefficient)} / {pValue(association.correlations.pearson.p_value)}</strong></div>
                  <div><span>Spearman ρ / raw p</span><strong>{number(association.correlations.spearman.coefficient)} / {pValue(association.correlations.spearman.p_value)}</strong></div>
                  <div><span>OLS GPI slope (95% model CI)</span><strong>{number(association.regression.coefficients.gpi.estimate)} ({number(association.regression.coefficients.gpi.confidence_low)}, {number(association.regression.coefficients.gpi.confidence_high)})</strong></div>
                  <div><span>OLS R²</span><strong>{number(association.regression.r_squared)}</strong></div>
                </div>
                <p className="method-note">Source: AISHE {filters.reportEdition}, academic year {filters.academicYear}; matched geography aggregates only. GER is measured in percent and GPI as a ratio. Correlation and one-predictor OLS describe association, not causation or employment outcomes. P-values are unadjusted; geographic independence is unverified and there is no survey-design adjustment.</p>
              </>
            ) : (
              <EmptyState title="No matched geographies" detail="GER and GPI require at least two compatible geographies for association analysis." />
            )}
          </section>
        </>
      ) : (
        <EmptyState title="No observations for this selection" detail="Try a different report edition, academic period or category." />
      )}
    </div>
  );
}

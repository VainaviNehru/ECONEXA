import { useEffect, useState } from "react";
import Plot from "../components/LazyPlot";
import EmptyState from "../components/EmptyState";
import KpiCard from "../components/KpiCard";
import {
  getEducationDistribution,
  getEducationEda,
  getEducationFrequencies,
  getEducationGenderComparison,
  getEducationRegional,
  getEducationStatistics,
  getHealth,
  getHypothesisCatalogue,
  getSources,
  getStatisticsMetadata,
  runHypothesisTest,
} from "../services/api";
import {
  isEducationFilterReady,
  reconcileEducationFilters,
} from "../utils/filters";

function formatNumber(value, digits = 4) {
  return Number.isFinite(value) ? value.toFixed(digits) : "Unavailable";
}

export default function Overview() {
  const [health, setHealth] = useState(null);
  const [sources, setSources] = useState([]);
  const [eda, setEda] = useState(null);
  const [statisticsMetadata, setStatisticsMetadata] = useState(null);
  const [statistics, setStatistics] = useState(null);
  const [distribution, setDistribution] = useState(null);
  const [frequencies, setFrequencies] = useState(null);
  const [regional, setRegional] = useState(null);
  const [genderComparison, setGenderComparison] = useState(null);
  const [hypothesisCatalogue, setHypothesisCatalogue] = useState([]);
  const [hypothesisId, setHypothesisId] = useState("ger_gender_difference");
  const [hypothesisResult, setHypothesisResult] = useState(null);
  const [hypothesisLoading, setHypothesisLoading] = useState(false);
  const [hypothesisError, setHypothesisError] = useState("");
  const [filters, setFilters] = useState({
    indicator: "ger",
    reportEdition: "aishe-2023-24",
    academicYear: "2023-24",
    category: "All",
    gender: "Both",
    geography: "",
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [statisticsLoading, setStatisticsLoading] = useState(true);
  const [statisticsError, setStatisticsError] = useState("");

  useEffect(() => {
    Promise.all([
      getHealth(),
      getSources(),
      getEducationEda({
        indicator: "ger",
        geography: "All India",
        geographyLevel: "country",
        category: "All",
        reportEdition: "aishe-2023-24",
        gender: "Both",
      }),
      getEducationEda({
        indicator: "gpi",
        geography: "All India",
        geographyLevel: "country",
        category: "All",
        reportEdition: "aishe-2023-24",
      }),
      getStatisticsMetadata(),
      getHypothesisCatalogue(),
    ])
      .then(([healthData, sourceData, gerData, gpiData, metadata, hypothesisData]) => {
        setHealth(healthData);
        setSources(sourceData);
        setEda({ ger: gerData, gpi: gpiData });
        setStatisticsMetadata(metadata);
        setHypothesisCatalogue(hypothesisData.hypotheses || []);
      })
      .catch((requestError) => setError(requestError.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!statisticsMetadata) return;
    setFilters((current) => {
      const reconciled = reconcileEducationFilters(current, statisticsMetadata);
      if (
        reconciled.reportEdition === current.reportEdition &&
        reconciled.academicYear === current.academicYear &&
        reconciled.category === current.category &&
        reconciled.geography === current.geography &&
        reconciled.gender === current.gender
      ) {
        return current;
      }
      return reconciled;
    });
  }, [statisticsMetadata]);

  useEffect(() => {
    if (!isEducationFilterReady(filters, statisticsMetadata)) return undefined;
    let active = true;
    setStatisticsLoading(true);
    setStatisticsError("");
    const requests = [
      getEducationStatistics(filters),
      getEducationDistribution(filters),
      getEducationFrequencies(filters),
      getEducationRegional(filters),
      filters.indicator === "ger"
        ? getEducationGenderComparison(filters)
        : Promise.resolve(null),
    ];
    Promise.all(requests)
      .then(([summary, distributionData, frequencyData, regionalData, comparison]) => {
        if (!active) return;
        setStatistics(summary);
        setDistribution(distributionData);
        setFrequencies(frequencyData);
        setRegional(regionalData);
        setGenderComparison(comparison);
      })
      .catch((requestError) => {
        if (active) {
          setStatisticsError(requestError.message);
        }
      })
      .finally(() => {
        if (active) setStatisticsLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filters, statisticsMetadata]);

  useEffect(() => {
    if (!hypothesisCatalogue.length || !isEducationFilterReady(filters, statisticsMetadata)) {
      return undefined;
    }
    const hypothesis = hypothesisCatalogue.find((item) => item.id === hypothesisId);
    if (!hypothesis?.available) {
      setHypothesisResult(null);
      setHypothesisLoading(false);
      setHypothesisError("");
      return undefined;
    }

    if (hypothesisId === "ger_gender_difference" && filters.indicator === "ger") {
      const comparisonMatchesFilters =
        genderComparison?.filters?.report_edition === filters.reportEdition &&
        genderComparison?.filters?.academic_year === filters.academicYear &&
        genderComparison?.filters?.category === filters.category;
      setHypothesisResult(comparisonMatchesFilters ? genderComparison : null);
      setHypothesisLoading(!comparisonMatchesFilters);
      setHypothesisError("");
      return undefined;
    }

    let active = true;
    setHypothesisLoading(true);
    setHypothesisError("");
    const request =
      hypothesisId === "ger_gender_difference"
        ? getEducationGenderComparison({ ...filters, indicator: "ger" })
        : runHypothesisTest(hypothesisId, filters);
    request
      .then((result) => {
        if (active) setHypothesisResult(result);
      })
      .catch((requestError) => {
        if (active) {
          setHypothesisResult(null);
          setHypothesisError(requestError.message);
        }
      })
      .finally(() => {
        if (active) setHypothesisLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filters, genderComparison, hypothesisCatalogue, hypothesisId]);

  if (loading) {
    return <div className="page-state">Loading service information…</div>;
  }

  if (error) {
    return (
      <div className="page-state error-state">
        <strong>Unable to connect to ECONEXA API</strong>
        <span>{error}</span>
      </div>
    );
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <span className="eyebrow">AISHE national overview</span>
          <h1>Education and Workforce Data Overview</h1>
        </div>
        <div className="status-pill">
          <span className="status-dot" />
          {health?.status === "ok" ? "API operational" : "Status unknown"}
        </div>
      </header>

      <section className="kpi-grid" aria-label="AISHE summary indicators">
        <KpiCard
          title="Mean All India GER"
          value={eda?.ger?.summary?.mean?.toFixed(2)}
          detail="Gross enrolment ratio (%); mean across included academic years"
        />
        <KpiCard
          title="Mean All India GPI"
          value={eda?.gpi?.summary?.mean?.toFixed(2)}
          detail="Gender parity index (ratio); mean across included academic years"
        />
        <KpiCard
          title="GER year points"
          value={eda?.ger?.summary?.count}
          detail="AISHE 2023-24 report series"
        />
        <KpiCard title="Registered sources" value={sources.length} detail="Official source metadata" />
      </section>

      <section className="chart-grid">
        <article className="chart-card chart-card-wide">
          <div className="card-header">
            <div>
              <span className="card-kicker">Higher education</span>
              <h2>AISHE indicators by academic year</h2>
            </div>
          </div>
          {eda?.ger?.time_series?.length ? (
            <Plot
              data={[
                {
                  x: eda.ger.time_series.map((row) => row.academic_year),
                  y: eda.ger.time_series.map((row) => row.mean),
                  type: "scatter",
                  mode: "lines+markers",
                  name: "GER",
                  line: { color: "#44b89a", width: 2 },
                },
                {
                  x: eda.gpi.time_series.map((row) => row.academic_year),
                  y: eda.gpi.time_series.map((row) => row.mean),
                  type: "scatter",
                  mode: "lines+markers",
                  name: "GPI",
                  yaxis: "y2",
                  line: { color: "#7aa2f7", width: 2 },
                },
              ]}
              layout={{
                autosize: true,
                height: 250,
                margin: { l: 48, r: 48, t: 12, b: 48 },
                paper_bgcolor: "#101923",
                plot_bgcolor: "#101923",
                font: { color: "#dce5ee", size: 11 },
                xaxis: { title: "Academic year", gridcolor: "#263541" },
                yaxis: { title: "GER (%)", gridcolor: "#263541" },
                yaxis2: {
                  title: "GPI ratio",
                  overlaying: "y",
                  side: "right",
                  gridcolor: "rgba(0,0,0,0)",
                },
                legend: { orientation: "h" },
              }}
              config={{ responsive: true, displayModeBar: false }}
              style={{ width: "100%", height: "250px" }}
            />
          ) : (
            <EmptyState
              title="No analytical dataset loaded"
              detail="Charts will appear after an official dataset is acquired, validated and processed."
            />
          )}
        </article>
        <article className="chart-card">
          <div className="card-header">
            <div>
              <span className="card-kicker">Data quality</span>
              <h2>Source readiness</h2>
            </div>
          </div>
          {sources.length ? (
            <div className="source-list">
              {sources.map((source) => (
                <div className="source-row" key={source.id}>
                  <span>{source.name}</span>
                  <b>{source.status}</b>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              title="No source records"
              detail="Register verified official source metadata before acquisition."
            />
          )}
        </article>
      </section>

      <section className="statistical-section" aria-label="Statistical analysis">
        <div className="card-header">
          <div>
            <span className="card-kicker">Statistical analysis</span>
            <h2>Descriptive and inferential summaries</h2>
          </div>
        </div>
        <p className="method-note">
          AISHE GER/GPI are education indicators, not workforce outcomes. Intervals below are
          model-based summaries of observed geography-level values; the source does not provide
          survey weights, strata or PSU information for design-based inference.
        </p>
        <div className="filters-row">
          <label className="filter-field">
            Indicator
            <select
              value={filters.indicator}
              onChange={(event) =>
                setFilters((current) => ({
                  ...current,
                  indicator: event.target.value,
                  gender: event.target.value === "ger" ? current.gender || "Both" : "",
                }))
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
                    statisticsMetadata,
                  ),
                )
              }
            >
              {(statisticsMetadata?.education?.report_editions || []).map((edition) => (
                <option key={edition.id} value={edition.id}>
                  {edition.id}
                </option>
              ))}
            </select>
          </label>
          <label className="filter-field">
            Academic year
            <select
              value={filters.academicYear}
              onChange={(event) =>
                setFilters((current) => ({ ...current, academicYear: event.target.value }))
              }
            >
              {(statisticsMetadata?.education?.report_editions
                .find((edition) => edition.id === filters.reportEdition)
                ?.academic_years || []
              ).map((year) => (
                <option key={year} value={year}>
                  {year}
                </option>
              ))}
            </select>
          </label>
          <label className="filter-field">
            Category
            <select
              value={filters.category}
              onChange={(event) =>
                setFilters((current) => ({ ...current, category: event.target.value }))
              }
            >
              {(statisticsMetadata?.education?.report_editions
                .find((edition) => edition.id === filters.reportEdition)
                ?.categories || []
              ).map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
          </label>
          <label className="filter-field">
            Geography
            <select
              value={filters.geography}
              onChange={(event) =>
                setFilters((current) => ({ ...current, geography: event.target.value }))
              }
            >
              <option value="">All state/UTs</option>
              {(statisticsMetadata?.education?.report_editions
                .find((edition) => edition.id === filters.reportEdition)
                ?.geographies || []
              ).map((geography) => (
                <option key={geography} value={geography}>
                  {geography}
                </option>
              ))}
            </select>
          </label>
          {filters.indicator === "ger" && (
            <label className="filter-field">
              Gender
              <select
                value={filters.gender}
                onChange={(event) =>
                  setFilters((current) => ({ ...current, gender: event.target.value }))
                }
              >
                {(statisticsMetadata?.education?.report_editions
                  .find((edition) => edition.id === filters.reportEdition)
                  ?.genders || []
                ).map((gender) => (
                  <option key={gender} value={gender}>
                    {gender}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
        {statisticsError ? (
          <div className="page-state error-state">
            <strong>Statistical analysis unavailable</strong>
            <span>{statisticsError}</span>
          </div>
        ) : statisticsLoading ? (
          <div className="page-state">Loading statistics…</div>
        ) : statistics?.summary?.count ? (
          <>
            <div className="kpi-grid">
              <KpiCard
                title="Observed geographies"
                value={statistics.summary.count}
                detail={`${filters.academicYear}; ${filters.reportEdition}`}
              />
              <KpiCard
                title={`Mean ${filters.indicator.toUpperCase()}`}
                value={statistics.summary.mean?.toFixed(2)}
                detail={filters.indicator === "ger" ? "Percent" : "Ratio"}
              />
              <KpiCard
                title="Median"
                value={statistics.summary.median?.toFixed(2)}
                detail={`IQR ${statistics.summary.iqr?.toFixed(2) ?? "Unavailable"}`}
              />
              <KpiCard
                title="Standard deviation"
                value={statistics.summary.standard_deviation?.toFixed(2) ?? "—"}
                detail={`n = ${statistics.summary.count}`}
              />
            </div>
            <div className="chart-grid">
              <article className="chart-card">
                <div className="card-header">
                  <div>
                    <span className="card-kicker">Distribution</span>
                    <h2>Geography-level histogram</h2>
                  </div>
                </div>
                <Plot
                  data={[
                    {
                      x: distribution?.histogram?.bins?.map(
                        (bin) => (bin.start + bin.end) / 2,
                      ),
                      y: distribution?.histogram?.bins?.map((bin) => bin.count),
                      width: distribution?.histogram?.bins?.map((bin) => bin.end - bin.start),
                      type: "bar",
                      marker: { color: "#44b89a" },
                      hovertemplate: "%{x:.2f}<br>Count: %{y}<extra></extra>",
                    },
                  ]}
                  layout={{
                    autosize: true,
                    height: 260,
                    margin: { l: 48, r: 16, t: 12, b: 48 },
                    paper_bgcolor: "#101923",
                    plot_bgcolor: "#101923",
                    font: { color: "#dce5ee", size: 11 },
                    xaxis: { title: filters.indicator === "ger" ? "GER (%)" : "GPI (ratio)", gridcolor: "#263541" },
                    yaxis: { title: "Geographies", gridcolor: "#263541" },
                    bargap: 0.05,
                  }}
                  config={{ responsive: true, displayModeBar: false }}
                  style={{ width: "100%", height: "260px" }}
                />
              </article>
              <article className="chart-card">
                <div className="card-header">
                  <div>
                    <span className="card-kicker">Uncertainty</span>
                    <h2>Mean and t-based interval</h2>
                  </div>
                </div>
                {statistics.confidence_interval.available ? (
                  <Plot
                    data={[
                      {
                        x: ["Observed geography mean"],
                        y: [statistics.confidence_interval.estimate],
                        type: "scatter",
                        mode: "markers",
                        marker: { color: "#7aa2f7", size: 12 },
                        error_y: {
                          type: "data",
                          symmetric: false,
                          array: [
                            statistics.confidence_interval.upper -
                              statistics.confidence_interval.estimate,
                          ],
                          arrayminus: [
                            statistics.confidence_interval.estimate -
                              statistics.confidence_interval.lower,
                          ],
                          color: "#7aa2f7",
                        },
                        hovertemplate: "%{x}<br>Mean: %{y:.2f}<extra></extra>",
                      },
                    ]}
                    layout={{
                      autosize: true,
                      height: 260,
                      margin: { l: 48, r: 16, t: 12, b: 48 },
                      paper_bgcolor: "#101923",
                      plot_bgcolor: "#101923",
                      font: { color: "#dce5ee", size: 11 },
                      yaxis: { title: filters.indicator === "ger" ? "GER (%)" : "GPI (ratio)", gridcolor: "#263541" },
                    }}
                    config={{ responsive: true, displayModeBar: false }}
                    style={{ width: "100%", height: "260px" }}
                  />
                ) : (
                  <EmptyState
                    title="Interval unavailable"
                    detail="At least two valid geographic observations are required."
                  />
                )}
                <p className="method-note">
                  {statistics.confidence_interval.interpretation ||
                    "An interval cannot be estimated from fewer than two observations."}
                </p>
              </article>
            </div>
            <div className="chart-grid">
              <article className="chart-card frequency-card">
                <div className="card-header">
                  <div>
                    <span className="card-kicker">Frequency distribution</span>
                    <h2>Reported records by category</h2>
                  </div>
                </div>
                <Plot
                  data={[
                    {
                      x: frequencies?.category_frequency?.categories?.map((row) => row.value),
                      y: frequencies?.category_frequency?.categories?.map((row) => row.count),
                      type: "bar",
                      marker: { color: "#7aa2f7" },
                      hovertemplate: "%{x}<br>Source rows: %{y}<extra></extra>",
                    },
                  ]}
                  layout={{
                    autosize: true,
                    height: 260,
                    margin: { l: 48, r: 16, t: 12, b: 64 },
                    paper_bgcolor: "#101923",
                    plot_bgcolor: "#101923",
                    font: { color: "#dce5ee", size: 11 },
                    xaxis: { title: "AISHE category", gridcolor: "#263541" },
                    yaxis: { title: "Table rows", gridcolor: "#263541" },
                  }}
                  config={{ responsive: true, displayModeBar: false }}
                  style={{ width: "100%", height: "260px" }}
                />
                <p className="method-note">
                  Counts represent extracted geography-level table rows (all reported genders for GER), not enrolment counts or population weights.
                </p>
              </article>
            </div>
            <div className="chart-grid">
              <article className="chart-card">
                <div className="card-header">
                  <div>
                    <span className="card-kicker">Regional comparison</span>
                    <h2>Observed geography values</h2>
                  </div>
                </div>
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr><th>Geography</th><th>{filters.indicator.toUpperCase()}</th><th>n</th></tr>
                    </thead>
                    <tbody>
                      {(regional?.results || []).map((row) => (
                        <tr key={row.geography}>
                          <td>{row.geography}</td>
                          <td>{row.value?.toFixed(2) ?? "—"}</td>
                          <td>1</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="method-note">One source-reported aggregate per geography; no district, age, sector or employment records are currently loaded.</p>
              </article>
              <article className="chart-card">
                <div className="card-header">
                  <div>
                    <span className="card-kicker">Gender comparison</span>
                    <h2>Paired Female − Male GER</h2>
                  </div>
                </div>
                {genderComparison && !filters.geography ? (
                  <>
                    <div className="comparison-metrics">
                      <div><span>Matched geographies</span><strong>{genderComparison.matched_geographies}</strong></div>
                      <div><span>Mean difference</span><strong>{genderComparison.difference_first_minus_second?.toFixed(2) ?? "—"} pp</strong></div>
                      <div><span>95% t interval</span><strong>
                        {genderComparison.confidence_interval.lower == null
                          ? "Unavailable"
                          : `${genderComparison.confidence_interval.lower.toFixed(2)} to ${genderComparison.confidence_interval.upper.toFixed(2)}`}
                      </strong></div>
                      <div><span>Cohen dz</span><strong>{genderComparison.cohen_dz?.toFixed(2) ?? "—"}</strong></div>
                    </div>
                    <p className="method-note">{genderComparison.interpretation}</p>
                  </>
                ) : filters.geography ? (
                  <EmptyState
                    title="Clear the geography filter"
                    detail="The paired gender comparison is calculated across matched state/UT values."
                  />
                ) : (
                  <EmptyState
                    title="Gender comparison unavailable"
                    detail="AISHE GPI is not disaggregated by gender; select GER to compare gender-specific values."
                  />
                )}
              </article>
            </div>
            <article className="chart-card chart-card-wide">
              <div className="card-header">
                <div>
                  <span className="card-kicker">Phase 20</span>
                  <h2>Exploratory hypothesis testing</h2>
                </div>
                <label className="filter-field">
                  Hypothesis
                  <select
                    value={hypothesisId}
                    onChange={(event) => setHypothesisId(event.target.value)}
                  >
                    {hypothesisCatalogue.map((item) => (
                      <option key={item.id} value={item.id} disabled={!item.available}>
                        {item.label}{item.available ? "" : " (unavailable)"}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              {hypothesisLoading ? (
                <div className="page-state">Running selected hypothesis test…</div>
              ) : hypothesisError ? (
                <div className="page-state error-state">
                  <strong>Hypothesis test unavailable</strong>
                  <span>{hypothesisError}</span>
                </div>
              ) : (
                <>
                  <p className="method-note">
                    {hypothesisCatalogue.find((item) => item.id === hypothesisId)?.research_question}
                  </p>
                  {filters.geography && (
                    <p className="method-note">
                      Evaluated across all matched state/UTs (single-geography filter applies to
                      descriptive summaries above only).
                    </p>
                  )}
                  {hypothesisResult ? (
                    <>
                      <div className="comparison-metrics">
                        <div>
                          <span>Test</span>
                          <strong>{hypothesisResult.test || "Paired two-sided t-test"}</strong>
                        </div>
                        <div>
                          <span>Valid observations / blocks</span>
                          <strong>
                            {hypothesisResult.matched_geographies ??
                              hypothesisResult.sample_size_complete_blocks ??
                              "Unavailable"}
                          </strong>
                        </div>
                        <div>
                          <span>Raw p-value</span>
                          <strong>
                            {formatNumber(
                              hypothesisResult.p_value_raw ??
                                hypothesisResult.paired_t_p_value,
                            )}
                          </strong>
                        </div>
                        <div>
                          <span>Statistic / degrees of freedom</span>
                          <strong>
                            {formatNumber(hypothesisResult.test_statistic, 3)} /{" "}
                            {formatNumber(hypothesisResult.degrees_of_freedom, 2)}
                          </strong>
                        </div>
                        <div>
                          <span>Adjusted p-value / alpha</span>
                          <strong>
                            {hypothesisResult.multiple_testing?.method
                              ? `${hypothesisResult.multiple_testing.method}; α=${hypothesisResult.alpha}`
                              : `Not adjusted; α=${hypothesisResult.alpha}`}
                          </strong>
                        </div>
                        <div>
                          <span>Effect size</span>
                          <strong>
                            {hypothesisResult.cohen_dz != null
                              ? `Cohen's dz ${formatNumber(hypothesisResult.cohen_dz, 3)}`
                              : hypothesisResult.kendalls_w != null
                                ? `Kendall's W ${formatNumber(hypothesisResult.kendalls_w, 3)}`
                                : "Unavailable"}
                          </strong>
                        </div>
                        <div>
                          <span>Model decision</span>
                          <strong>{hypothesisResult.model_decision || "Not testable"}</strong>
                        </div>
                      </div>
                        {hypothesisResult.difference_first_minus_second != null &&
                          hypothesisResult.confidence_interval?.lower != null &&
                          hypothesisResult.confidence_interval?.upper != null && (
                            <Plot
                              data={[
                                {
                                  x: [hypothesisResult.difference_first_minus_second],
                                  y: ["Female − Male"],
                                  type: "scatter",
                                  mode: "markers",
                                  marker: { color: "#44b89a", size: 12 },
                                  error_x: {
                                    type: "data",
                                    array: [
                                      hypothesisResult.confidence_interval.upper -
                                        hypothesisResult.difference_first_minus_second,
                                    ],
                                    arrayminus: [
                                      hypothesisResult.difference_first_minus_second -
                                        hypothesisResult.confidence_interval.lower,
                                    ],
                                    visible: true,
                                    color: "#7aa2f7",
                                  },
                                },
                              ]}
                              layout={{
                                autosize: true,
                                height: 150,
                                margin: { l: 100, r: 24, t: 12, b: 42 },
                                paper_bgcolor: "#101923",
                                plot_bgcolor: "#101923",
                                font: { color: "#dce5ee", size: 11 },
                                xaxis: { title: "Mean GER difference (percentage points)", zeroline: true, gridcolor: "#263541" },
                                yaxis: { gridcolor: "#263541" },
                                showlegend: false,
                              }}
                              config={{ responsive: true, displayModeBar: false }}
                              style={{ width: "100%", height: "150px" }}
                            />
                          )}
                        {hypothesisResult.pairwise_results?.length > 0 && (
                          <Plot
                            data={[
                              {
                                x: hypothesisResult.pairwise_results.map(
                                  (item) => item.median_difference,
                                ),
                                y: hypothesisResult.pairwise_results.map(
                                  (item) => `${item.first_group} − ${item.second_group}`,
                                ),
                                type: "bar",
                                orientation: "h",
                                marker: { color: "#44b89a" },
                                hovertemplate: "%{y}<br>Median paired difference: %{x:.2f} pp<extra></extra>",
                              },
                            ]}
                            layout={{
                              autosize: true,
                              height: Math.max(180, hypothesisResult.pairwise_results.length * 28),
                              margin: { l: 120, r: 24, t: 12, b: 44 },
                              paper_bgcolor: "#101923",
                              plot_bgcolor: "#101923",
                              font: { color: "#dce5ee", size: 11 },
                              xaxis: { title: "Median paired GER difference (percentage points)", zeroline: true, gridcolor: "#263541" },
                              yaxis: { gridcolor: "#263541" },
                              showlegend: false,
                            }}
                            config={{ responsive: true, displayModeBar: false }}
                            style={{
                              width: "100%",
                              height: `${Math.max(180, hypothesisResult.pairwise_results.length * 28)}px`,
                            }}
                          />
                        )}
                      {hypothesisResult.confidence_interval && (
                        <p className="method-note">
                          {(hypothesisResult.confidence_interval.confidence_level * 100).toFixed(0)}%
                          {' '}model-based interval:{" "}
                          {formatNumber(hypothesisResult.confidence_interval.lower, 2)} to{" "}
                          {formatNumber(hypothesisResult.confidence_interval.upper, 2)}
                          {hypothesisResult.difference_first_minus_second != null
                            ? ` percentage points; t=${formatNumber(hypothesisResult.test_statistic, 3)}, df=${formatNumber(hypothesisResult.degrees_of_freedom, 2)}`
                            : ""}
                        </p>
                      )}
                      {hypothesisResult.confidence_interval_note && (
                        <p className="method-note">{hypothesisResult.confidence_interval_note}</p>
                      )}
                      {hypothesisResult.pairwise_results?.length > 0 && (
                        <div className="table-scroll">
                          <table>
                            <thead>
                              <tr>
                                <th>Contrast</th><th>Matched n</th><th>Median difference</th>
                                <th>Median CI</th><th>Raw p</th><th>Holm-adjusted p</th><th>Effect</th>
                              </tr>
                            </thead>
                            <tbody>
                              {hypothesisResult.pairwise_results.map((item) => (
                                <tr key={`${item.first_group}-${item.second_group}`}>
                                  <td>{item.first_group} − {item.second_group}</td>
                                  <td>{item.sample_size}</td>
                                  <td>{formatNumber(item.median_difference, 2)}</td>
                                  <td>
                                    {item.confidence_interval?.lower == null
                                      ? "Unavailable"
                                      : `${formatNumber(item.confidence_interval.lower, 2)} to ${formatNumber(item.confidence_interval.upper, 2)}`}
                                  </td>
                                  <td>{formatNumber(item.p_value_raw)}</td>
                                  <td>{formatNumber(item.p_value_adjusted)}</td>
                                  <td>{formatNumber(item.rank_biserial, 3)}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}
                      <p className="method-note">
                        H0: {hypothesisResult.null_hypothesis}
                        <br />
                        H1: {hypothesisResult.alternative_hypothesis}
                      </p>
                      <p className="method-note">
                        {hypothesisResult.interpretation}
                        {" "}AISHE geography aggregates only; results are exploratory, not survey-adjusted
                        or nationally representative. Published PLFS state/UT estimates are available
                        separately, but workforce tests are not implemented. Statistical significance does not establish practical importance
                        or causation.
                      </p>
                      <p className="method-note">
                        Source: AISHE; reference: {hypothesisResult.report_edition || filters.reportEdition}
                        {hypothesisResult.academic_year
                          ? `, ${hypothesisResult.academic_year}`
                          : hypothesisResult.academic_years?.length
                            ? `, ${hypothesisResult.academic_years.join(", ")}`
                            : ""}
                        {hypothesisResult.category ? `, ${hypothesisResult.category}` : ""}.
                        {" "}Cohen's dz standardizes the paired mean difference; Kendall's W summarizes
                        rank concordance; neither alone establishes practical impact.
                        {" "}Separate hypothesis families/requests are not globally multiplicity-adjusted.
                      </p>
                      {hypothesisResult.assumption_checks && (
                        <details>
                          <summary>Assumptions and diagnostics</summary>
                          <ul>
                            {Object.entries(hypothesisResult.assumption_checks).map(([name, check]) => (
                              <li key={name}>
                                <strong>{name.replaceAll("_", " ")}: {check.status}</strong>
                                {check.reason ? ` — ${check.reason}` : ""}
                                {check.p_value != null
                                  ? ` (diagnostic p=${formatNumber(check.p_value)})`
                                  : ""}
                              </li>
                            ))}
                          </ul>
                        </details>
                      )}
                    </>
                  ) : (
                    <EmptyState
                      title="No testable observations"
                      detail="The selected hypothesis has insufficient matched AISHE observations for this filter."
                    />
                  )}
                </>
              )}
            </article>
          </>
        ) : (
          <EmptyState
            title="No observations for these filters"
            detail="Choose a report edition, academic year and category available in the validated AISHE extracts."
          />
        )}
      </section>
    </div>
  );
}

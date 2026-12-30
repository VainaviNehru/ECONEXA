import { useEffect, useState } from "react";
import EmptyState from "../components/EmptyState";
import KpiCard from "../components/KpiCard";
import {
  getPlfsHistoricalEstimates,
  getPlfsHistoricalMetadata,
} from "../services/api";
import { downloadCsv } from "../services/exports";
import { formatPlfsValue, getPaginationState } from "../utils/pagination";

const PAGE_SIZE = 50;

export default function HistoricalPlfsPage() {
  const [metadata, setMetadata] = useState(null);
  const [metaLoading, setMetaLoading] = useState(true);
  const [metaError, setMetaError] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [genderFilter, setGenderFilter] = useState("");
  const [sectorFilter, setSectorFilter] = useState("");
  const [offset, setOffset] = useState(0);
  const [payload, setPayload] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setMetaLoading(true);
    setMetaError("");
    getPlfsHistoricalMetadata()
      .then((result) => {
        if (active) setMetadata(result);
      })
      .catch((requestError) => {
        if (active) setMetaError(requestError.message);
      })
      .finally(() => {
        if (active) setMetaLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!metadata?.available) return undefined;
    let active = true;
    setLoading(true);
    setError("");
    getPlfsHistoricalEstimates({
      state: stateFilter || undefined,
      gender: genderFilter || undefined,
      sector: sectorFilter || undefined,
      limit: PAGE_SIZE,
      offset,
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
  }, [metadata, stateFilter, genderFilter, sectorFilter, offset]);

  if (metaLoading) {
    return <div className="page-state">Loading historical PLFS metadata…</div>;
  }

  if (metaError) {
    return (
      <div className="page-state error-state">
        <strong>Historical PLFS API unavailable</strong>
        <span>{metaError}</span>
      </div>
    );
  }

  if (!metadata?.available) {
    return (
      <div className="page">
        <header className="page-header">
          <div>
            <span className="eyebrow">MoSPI Official PLFS API</span>
            <h1>Historical PLFS Estimates</h1>
          </div>
        </header>
        <EmptyState
          title="No historical PLFS records loaded"
          detail="Historical published API estimates have not been imported into PostgreSQL yet."
        />
      </div>
    );
  }

  const records = payload?.records || [];
  const total = payload?.pagination?.total_observations ?? metadata.total_observations;
  const pagination = getPaginationState({
    offset,
    pageSize: PAGE_SIZE,
    total,
    returnedCount: records.length,
  });
  const { canPrev, canNext } = pagination;

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <span className="eyebrow">MoSPI Official PLFS API · Separate Methodology</span>
          <h1>Historical PLFS Estimates (Agriculture Year)</h1>
        </div>
        <button
          type="button"
          className="action-button"
          disabled={!records.length}
          onClick={() =>
            downloadCsv(
              "econexa-plfs-historical-page.csv",
              records.map((row) => ({
                year_type: row.year_type,
                year: row.year,
                indicator_code: row.indicator_code,
                state: row.state,
                gender: row.gender,
                sector: row.sector,
                age_group: row.age_group,
                weekly_status: row.weekly_status,
                religion: row.religion,
                social_group: row.social_group,
                general_education: row.general_education,
                value: row.value,
                unit: row.unit,
                row_hash: row.row_hash,
              })),
            )
          }
        >
          Export Page CSV
        </button>
      </header>

      <p className="method-note module-limitations">
        Agriculture Year {(metadata.years || []).join(", ")} observations come from the
        official MoSPI PLFS API and are kept strictly separate from the revamped Calendar
        Year 2025 PLFS methodology. Source-provided <code>NULL</code> estimates are never
        converted to zero or imputed.
      </p>

      <section className="kpi-grid" aria-label="Historical PLFS summary">
        <KpiCard
          title="Total observations"
          value={metadata.total_observations}
          detail={(metadata.year_types || []).join(", ")}
        />
        <KpiCard
          title="Numeric estimates"
          value={metadata.numeric_observations}
          detail="Valid published percentages"
        />
        <KpiCard
          title="Source-provided NULL"
          value={metadata.null_observations}
          detail="Preserved as SQL NULL"
        />
        <KpiCard
          title="Filtered total"
          value={total}
          detail={`Showing ${records.length} from offset ${offset}`}
        />
      </section>

      <div className="filters-row">
        <label className="filter-field">
          State / UT
          <select
            value={stateFilter}
            onChange={(event) => {
              setStateFilter(event.target.value);
              setOffset(0);
            }}
          >
            <option value="">All states / UTs</option>
            {(metadata.states || []).map((stateName) => (
              <option key={stateName} value={stateName}>
                {stateName}
              </option>
            ))}
          </select>
        </label>
        <label className="filter-field">
          Gender
          <select
            value={genderFilter}
            onChange={(event) => {
              setGenderFilter(event.target.value);
              setOffset(0);
            }}
          >
            <option value="">All</option>
            <option value="male">male</option>
            <option value="female">female</option>
            <option value="person">person</option>
          </select>
        </label>
        <label className="filter-field">
          Sector
          <select
            value={sectorFilter}
            onChange={(event) => {
              setSectorFilter(event.target.value);
              setOffset(0);
            }}
          >
            <option value="">All</option>
            <option value="rural">rural</option>
            <option value="urban">urban</option>
            <option value="rural + urban">rural + urban</option>
          </select>
        </label>
      </div>

      <section className="chart-card">
        <div className="card-header">
          <div>
            <span className="card-kicker">Published API records</span>
            <h2>Source-reported observations</h2>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <span className="method-note" style={{ margin: 0 }}>
              Page {pagination.currentPage} of {pagination.totalPages} ({pagination.rangeStart}–{pagination.rangeEnd} of {pagination.safeTotal})
            </span>
            <button
              type="button"
              className="action-button"
              disabled={!canPrev || loading}
              onClick={() => setOffset(pagination.prevOffset)}
            >
              Previous
            </button>
            <button
              type="button"
              className="action-button"
              disabled={!canNext || loading}
              onClick={() => setOffset(pagination.nextOffset)}
            >
              Next
            </button>
          </div>
        </div>

        {loading ? (
          <div className="page-state">Loading historical PLFS observations…</div>
        ) : error ? (
          <div className="page-state error-state">
            <strong>Unable to load historical observations</strong>
            <span>{error}</span>
          </div>
        ) : records.length ? (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>State / UT</th>
                  <th>Year</th>
                  <th>Gender</th>
                  <th>Sector</th>
                  <th>Age group</th>
                  <th>Education</th>
                  <th>Social group</th>
                  <th>Value (%)</th>
                </tr>
              </thead>
              <tbody>
                {records.map((row) => (
                  <tr key={row.row_hash}>
                    <td>{row.state}</td>
                    <td>{row.year}</td>
                    <td>{row.gender}</td>
                    <td>{row.sector}</td>
                    <td>{row.age_group}</td>
                    <td>{row.general_education}</td>
                    <td>{row.social_group}</td>
                    <td>{formatPlfsValue(row.value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            title="No matching observations"
            detail="Adjust the state, gender, or sector filters to view published records."
          />
        )}
      </section>
    </div>
  );
}

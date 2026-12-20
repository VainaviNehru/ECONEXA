# ECONEXA Development Roadmap

Status reflects verified source code and available data, not planned or
unvalidated capabilities.

| Phase | Scope | Status |
|---|---|---|
| 1-14 | Architecture, backend/database, pipelines and initial dashboard | Implemented; existing runtime was previously validated |
| 15 | Official dataset acquisition | AISHE reports and PLFS 2025 Annual Report acquired; PLFS microdata remain access-controlled |
| 16 | Cleaning and data quality | AISHE extraction/profile and PLFS report-table validation implemented; source limitations remain documented |
| 17 | PostgreSQL population and lineage | 3,979 AISHE plus 1,296 PLFS aggregates previously loaded; migration 007 |
| 18 | Exploratory data analysis | Partial: AISHE GER/GPI and PLFS published LFPR/WPR/unemployment aggregates; no district, sector or occupation tables |
| 19 | Descriptive and inferential statistics | Partial: descriptive PLFS comparisons and AISHE statistics; no PLFS design-adjusted inference |
| 20 | Hypothesis testing | Partial: supported AISHE comparisons only; workforce hypotheses unavailable |

## Current dashboard capabilities

- Overview: live service/data status and AISHE summaries.
- Regional Intelligence: filtered AISHE comparisons and source-published PLFS
  state/UT workforce estimates.
- Education & Skills: AISHE category-level education summaries; no skill-gap
  claims are generated from enrolment alone.
- Employment Trends: one-year PLFS estimates and a separately labeled AISHE
  education-indicator history; no workforce trend is inferred.
- Statistical Analysis: AISHE statistics/tests and PLFS descriptive
  distributions, matched group differences, correlations and outlier screens.
- Workforce clustering: exploratory K-means similarity view for the PLFS 2025
  state/UT cross-section; no forecast or significance claims.
- Forecasting: an explicit unavailable state until compatible workforce
  targets exist and a baseline can be validated.
- Data Quality: registered sources and database import lineage.

## Blockers to workforce and ML phases

1. Acquire PLFS public-use microdata through its official access workflow;
   preserve its documentation, reference periods and sample-design values.
2. Validate weights, strata, PSU and population definitions before
   design-adjusted estimates or tests are implemented.
3. Inspect and validate district geography data and matching boundary files
   before adding maps.
4. Build and backtest employment forecasts only after a compatible,
   sufficiently long workforce time series is loaded.
5. Implement skill-gap measures only after compatible skill/qualification
   supply and labour-demand evidence is available.

The backend and frontend source tests pass. Current health/readiness and
frontend HTTP requests time out; Docker Desktop logs show Docker API `/_ping`
I/O timeouts despite the UI's Running status. Container logs, migration state
and live database connectivity cannot be verified until the Docker Engine/API
proxy recovers. Latest source changes are not deployed.

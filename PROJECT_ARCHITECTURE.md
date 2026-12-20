# ECONEXA Project Architecture

## Architectural Flow

```text
Official Sources
  -> Acquisition/Checksum/Manifest
  -> Raw Snapshot
  -> Cleaning and Standardization
  -> PostgreSQL Staging/Analytical Tables
  -> Data Science and Statistical Modules
  -> Limited ML Components
  -> Versioned FastAPI
  -> React/Plotly Dashboard
```

## Backend

- `app/api/v1`: versioned HTTP routing.
- `app/core`: configuration and logging.
- `app/db`: SQLAlchemy sessions and declarative base.
- `app/models`: analytical and provenance ORM models.
- `app/pipelines/acquisition`: source files and manifests.
- `app/pipelines/processing`: cleaning and quality assessment.
- `app/data_science`: EDA, statistics, regional analysis, skill-gap and trend logic.
- `app/api/v1/routes/statistics.py`: database-backed descriptive distributions,
  regional comparisons and explicitly qualified confidence intervals.
- `app/api/v1/routes/eda.py`: AISHE education EDA; filtered PLFS estimates,
  matched group differences, indicator correlations and exploratory clusters.
- `app/data_science/workforce_analysis.py`: matched aggregate comparisons,
  IQR diagnostics and correlation reporting for published PLFS observations.
- `app/pipelines/loading/plfs.py`: idempotent PLFS annual-report import with
  source checksum, processing version, quality report and provenance.
- `app/api/v1/routes/hypothesis_tests.py`: catalogue and database-backed
  matched-geography AISHE GER hypothesis endpoints.
- `app/data_science/hypothesis_testing.py`: paired t inference, Friedman
  repeated-measures comparisons, Wilcoxon post-hoc tests and Holm correction.
- `app/ml`: chronological forecasting, clustering and regression baselines.
- `migrations`: PostgreSQL/Alembic schema history.

## Frontend

- `src/components`: reusable shell, KPI and empty-state components.
- `src/pages/Overview.jsx`: overview and existing AISHE statistics/hypothesis
  views.
- `src/pages/StatisticalAnalysisPage.jsx`: AISHE descriptive and supported
  hypothesis-test view plus PLFS rate distributions, descriptive group
  comparisons, correlations and exploratory state/UT clusters.
- `src/pages/DataModulePage.jsx`: regional, education, indicator-history,
  published workforce-estimate, forecasting-readiness and provenance/import
  views.
- `src/services`: API integration and CSV export.
- `src/styles.css`: enterprise dark theme.
- CSV exports quote cells and prefix formula-like string values; Print / Save
  PDF uses the browser print dialog.

## Data Principles

- Raw files remain immutable and checksum-addressed.
- Analytical facts carry source-ingestion provenance.
- Education observations retain their AISHE report edition; overlapping years
  are filtered to a single edition in statistical endpoints.
- Geographic boundaries are matched by boundary year.
- Measured skill gaps differ structurally from estimated proxies.
- ML runs include validation and limitations.

## Statistical Methods and Current Data Limits

- The loaded AISHE data contains aggregate GER (%) and GPI (ratio), by
  geography, category, gender where reported, academic year and report edition.
- Distribution summaries use finite imported values only; preprocessing-rejected
  or missing source rows are not imputed or represented as zero.
- Sample variance and standard deviation use `ddof=1`; percentiles use Pandas'
  linear interpolation; the coefficient of variation is undefined for a zero
  mean.
- Student-t intervals and paired t comparisons are exposed as IID-model
  references over observed geography values. They are not survey-design
  estimates and do not establish population-level statistical significance.
- Unit-level PLFS weight, strata and primary sampling-unit values are not
  loaded. The public-report state aggregates support descriptive comparisons;
  survey-design inference and workforce hypothesis tests remain unavailable
  until microdata are legitimately acquired and implemented. Matched PLFS
  group differences and state-level correlations intentionally omit p-values
  and confidence intervals.
- Phase 20 tests are restricted to observed AISHE GER differences by gender,
  category and academic period. Paired t and rank-based results are explicitly
  exploratory geography-level models; they are not survey-adjusted, nationally
  representative or causal findings. Wilcoxon symmetry and geographic
  independence are not verified.
- GER/GPI correlation and the one-predictor OLS model are exploratory matched
  geography associations. They do not predict or explain employment, and
  neither correlation nor regression implies causality.
- Dashboard export and print cover the currently displayed AISHE and provenance
  views; they do not create an employment report or synthesize missing data.

## PLFS Workforce Data Status

- The imported workforce table contains source-reported 2025 annual LFPR, WPR
  and unemployment rates by state/UT, age group, rural/urban area and gender,
  plus the separately published All India estimates.
- PLFS data are linked to the source report through ingestion provenance;
  AISHE education indicators remain in their separate analytical table.
- Official catalog/layout documents identify survey weights, strata and PSU
  fields, but household/person microdata and the values of those design fields
  are not loaded. The dashboard does not calculate survey-design standard
  errors or workforce significance tests.
- One annual cross-section supports descriptive state and subgroup comparisons
  plus exploratory geographic similarity only. It is not used for a
  time-series forecast; district, sector and occupation estimates are not
  inferred from the available tables.
- K-means clustering uses the three published 2025 rates after standardizing
  features. It is an exploratory similarity view only; the indicators are
  definitionally related and cluster stability cannot be evaluated with one
  year. Regression from these rates is not exposed because there are no
  independent explanatory workforce covariates in the loaded aggregates.
- Compose-published PostgreSQL, API and UI ports are bound to loopback for the
  local-development configuration; public hosting needs an explicit
  authenticated/reverse-proxy deployment setup.

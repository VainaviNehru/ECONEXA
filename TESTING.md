# ECONEXA Testing

## Current Test Scope

Phase 3 includes a focused FastAPI health-endpoint test.

```powershell
cd D:\Econexa\backend
python -m pytest -q
```

## Phase 3 Verification Results

- Python 3.11.1 available.
- Backend dependencies installed successfully.
- Health test: 1 passed.
- Health endpoint HTTP smoke test: `200 OK`.
- Alembic initial migration: PostgreSQL SQL generated successfully offline.
- Local PostgreSQL migration execution: blocked because Docker Desktop's Linux
  engine was not running.
- Data source APIs: no database-backed source records have been seeded.

## Planned Testing

Later phases must add:

- Acquisition manifest and checksum tests.
- CSV/Excel schema validation tests.
- Missing-value and duplicate-detection tests.
- Statistical method tests with fixed small fixtures.
- Hypothesis-test and confidence-interval tests.
- Region and time-series aggregation tests.
- Measured-versus-estimated skill-gap classification tests.
- Forecast backtesting and baseline comparison tests.
- Cluster stability tests.
- Database migration upgrade/downgrade tests.
- API integration tests with a disposable PostgreSQL database.
- Frontend component and chart tests.

## Phase 5 Verification Results

- Descriptive summary test: passed.
- Pearson correlation test: passed.
- Welch two-sample t-test test: passed.
- Mean confidence interval test: passed.
- OLS regression coefficient and interval test: passed.

## Phase 6 Verification Results

- State-level workforce aggregation test: passed.
- No fabricated India boundary or regional statistic is stored.

## Phase 7 Verification Results

- Estimated supply-to-employment proxy test: passed.
- Measured-gap provenance requirement test: passed.

## Phase 8 Verification Results

- Moving-average and period-change test: passed.
- Linear trend test: passed.
- Kendall trend association test: passed.

## Phase 9 Verification Results

- Chronological forecast backtest test: passed.
- Regional K-Means clustering test: passed.
- Linear versus Ridge employment regression test: passed.

## Phase 10 Verification Results

- Frontend dependency installation: passed.
- Production dependency audit: 0 vulnerabilities.
- Vite production build: passed.
- Development server HTTP smoke test: 200 OK.
- Dashboard uses empty/loading/error states and does not present placeholder
  values as analytical results.

## Phase 11 Verification Results

- Frontend API base changed to same-origin `/api/v1`.
- Vite development proxy configured for FastAPI at port 8000.
- Verified official source records are included in migration `002_sources`.
- Complete migrations `001_initial` and `002_sources` generate valid PostgreSQL SQL offline.
- Backend suite: 15 passed.
- Frontend production build: passed.

## Phase 12 Verification Results

- Final migration chain `001_initial -> 002_sources -> 003_indexes`: generated successfully.
- Backend suite: 15 passed.
- Frontend production build: passed.
- Frontend production dependency audit: 0 vulnerabilities.
- Docker Compose configuration: resolved successfully.
- Live PostgreSQL, Docker image build and container startup: not executed because
  the Docker Desktop Linux engine was unavailable in this environment.

## Phase 14 Verification Results

- Docker Desktop Linux engine: running.
- PostgreSQL 16 container: running and healthy.
- Persistent volume: `econexa_pgdata`.
- Alembic live migrations: passed through `003_indexes (head)`.
- Application tables: 11 created, plus `alembic_version`.
- Insert/update/select/delete temporary source record: passed; temporary record deleted.
- Backend container: running and healthy.
- `/api/v1/health`: HTTP 200.
- `/api/v1/ready`: HTTP 200 and database connection confirmed.
- `/api/v1/sources`: HTTP 200 and five source metadata records returned.

## Phase 4 Verification Results

- CSV acquisition test: passed.
- Excel acquisition test: passed.
- Column normalization and string trimming test: passed.
- Missing-value and duplicate assessment test: passed.
- SHA-256 checksum test: passed.
- No official dataset was downloaded or treated as analytically usable during
  Phase 4. Source provenance and quality are testable at the pipeline level,
  but actual data schemas remain to be inspected.

## Phase 15 Verification Results

- Acquisition suite: 18 backend tests passed, including JSON, ZIP, and duplicate-download checks.
- Two AISHE PDFs downloaded successfully with HTTP 200.
- Both files passed `%PDF-` signature checks.
- Both files passed size and SHA-256 registry validation.
- No record counts or table columns are claimed until PDF table extraction.
- PLFS unit-level microdata was not downloaded because login is required.
- Census exact tables were not downloaded because direct official file URLs were not verified.
- data.gov.in returned HTTP 403.
- MSDE returned HTTP 403.

## Phase 16 Verification Results

- Complete backend suite: 24 passed.
- Two AISHE PDFs profiled successfully.
- 2023-24 report: 337 pages; 384 detected tables; 351 tables with text.
- 2022-23 report: 358 pages; 461 detected tables; 436 tables with text.
- Extracted GPI rows: 1,110.
- Extracted GER rows: 3,312.
- GPI quality status: Warning.
- GPI missing values: 100.
- GER quality status: Warning.
- GER missing values: 283.
- GER values above 100 remain flagged for denominator/extraction review.
- GPI values above 10 remain flagged for outlier review.

## Phase 17 Verification Results

- Migration head: `005_education_geography`.
- Live education observations: 3,979.
- Live GPI observations: 1,008.
- Live GER observations: 2,971.
- Dataset ingestions: 2.
- Import runs: 2 completed.
- GPI rejected: 102 (100 missing, 2 outliers).
- GER rejected: 341 (283 missing, 49 outliers, 9 exact duplicates).
- Safe rerun: no additional education observations inserted.
- `/api/v1/data/imports`: HTTP 200.
- `/api/v1/data/education/coverage`: HTTP 200.

## Phase 18 Verification Results

- Complete backend suite: 27 passed.
- Frontend production build: passed.
- Live All India GER endpoint: HTTP 200.
- Live All India GPI endpoint: HTTP 200.
- Live frontend port: HTTP 200 on `8080`.
- GER All India summary count: 27; missing: 10.
- GPI All India summary count: 10; missing: 27.
- Employment, unemployment and LFPR analysis: unverified because data is absent.

## Phase 19 Statistical Analysis

- Backend suite: **36 passed**, with two existing dependency deprecation
  warnings.
- Backend syntax compilation: passed.
- Frontend production build: passed; Vite reports a ~4.98 MB JavaScript chunk
  (~1.55 MB gzip) above its 500 kB advisory threshold.
- `npm run test`: no frontend test files are configured; Vitest exits with
  “No test files found.” The served UI was browser-checked against the live API.
- Migration `006_education_report_edition`: applied; migration head verified
  directly in PostgreSQL.
- Report-edition backfill: 2,971 GER and 1,008 GPI records assigned source
  edition; no analytical observations were inserted or deleted.
- Final live database: 3,979 education observations (1,977 from
  `aishe-2022-23`; 2,002 from `aishe-2023-24`) and **0** workforce
  observations.
- Live `/statistics/metadata`, `/education/descriptive`, `/distribution`,
  `/frequencies`, `/regional`, and `/comparison` endpoints returned HTTP 200.
  Invalid histogram bin count returned HTTP 422.
- Live default `aishe-2023-24`, academic year `2023-24`, category `All`,
  state/UT results: GER n=36, mean=31.8972%, model-based 95% interval
  [27.0491, 36.7454]; GPI n=36, mean=1.2239, interval
  [1.1172, 1.3306]. These are observed geographic summaries, not
  design-based population estimates.
- Paired Female-minus-Male GER across 36 matched state/UTs: +4.4861
  percentage points; t-based interval [2.8115, 6.1608]; p=0.00000425 and
  Cohen's dz=0.9064. The endpoint labels this descriptive-model-only; it does
  not support population-level significance claims.
- Live single-geography filter: Kerala returned n=1 and correctly omitted the
  interval. Browser interaction verified GER/GPI switching, geography/year
  filtering, charts, and the GPI gender-filter state.
- No weights, strata or PSU metadata were found. No PLFS employment outcomes,
  LFPR, WPR, unemployment, age, sector, district, education-to-employment
  comparison or workforce inference is available.
- The source datasets retain Warning status. Missing/out-of-range rows were
  rejected during earlier preprocessing and are not represented as zeros;
  malformed/ambiguous geography labels remain unreconciled and are not merged.

## Phase 20 Hypothesis Testing

- Backend regression and Phase 20 suite: **53 passed**, with two existing
  dependency deprecation warnings.
- Production frontend build: passed. Vite reports the existing Plotly-heavy
  JavaScript bundle is about 4.99 MB, above its 500 kB advisory threshold.
- Frontend `npm test`: no test files are configured; Vitest exits with
  “No test files found.” Browser verification was used for this UI integration.
- Live PostgreSQL checks using the current backend code returned HTTP 200 for
  the hypothesis catalogue, category test, period test and gender comparison.
  The catalogue reports workforce hypotheses unavailable.
- Live AISHE `aishe-2023-24`, academic year `2023-24`, state/UT checks:
  category Friedman test used 24 complete matched geographies (raw p =
  0.0045166); the across-period Friedman test used 36 complete geographies
  (raw p = 1.91997e-9); paired Female-minus-Male GER used 36 matched
  geographies (p = 4.25069e-6). These are exploratory aggregate-geography
  model results, not survey-adjusted or nationally representative inference.
- Browser verification against the local Vite build and current backend
  confirmed the catalogue selector, live category test results, Holm-adjusted
  pairwise table and Plotly comparison render.
- No survey weights, strata or PSU fields are present. Wilcoxon paired-
  difference symmetry and geographic independence remain unverified; the
  dashboard reports these limitations. The Friedman omnibus has no interval;
  pairwise median differences use exact order-statistic intervals only when
  the requested confidence level is attainable, with no multiplicity
  adjustment to the intervals.
- The already-running Docker images on ports 8000/8080 predate these source
  changes and were not rebuilt or restarted. Phase 20 source code, live
  PostgreSQL integration, local UI and production build were validated, but
  deployment of updated images remains unverified.

## Current dashboard integration verification

- Backend full suite: **57 passed**, with two existing dependency deprecation
  warnings.
- Frontend export-helper tests: **3 passed** after fixing null-cell CSV
  serialization. They cover quoting/missing fields, formula-like strings and
  empty input.
- Frontend production build: passed. Vite still reports the Plotly-heavy
  JavaScript bundle above its 500 kB advisory threshold.
- Live `/ready` and `/statistics/education/associations` checks passed after
  rebuilding the app images; association matched 36 geographies. Live metadata
  reports workforce observations and survey design unavailable; two AISHE
  import runs are present.
- Updated browser navigation was verified for Regional Intelligence, Education
  & Skills, Employment Trends, Statistical Analysis, Forecasting and Data
  Quality. Real filtered AISHE values rendered; unsupported workforce outputs
  remained unavailable.
- Backend and frontend containers were recreated from updated images. The
  PostgreSQL container stayed healthy, migration head remained
  `006_education_report_edition`, and the persistent volume was not removed or
  reset.
- The final frontend image, including the GER/GPI association panel and
  corrected p-value display, was rebuilt and served successfully. Browser
  checks confirmed live matched-geography results, the category-test view, and
  Data Quality import/rejection counts.
- Regional edition/year/indicator filters returned matching live results.
  Browser inspection of the CSV Blob confirmed its MIME type, headers and
  actual AISHE rows; the browser harness did not surface a native download

## PLFS Workforce Data Integration

- Backend regression suite: **69 passed**, with two existing dependency
  deprecation warnings.
- Frontend production build: passed. Vite retains its existing advisory for
  the large Plotly-heavy JavaScript chunk.
- Frontend tests: **3 passed**.
- Alembic migration `007_plfs_estimates` applied to the existing PostgreSQL
  database. The PostgreSQL service and named `econexa_pgdata` volume were
  retained; no reset or volume removal was performed.
- Loader result: **1,296 inserted, 0 rejected**, validation `Passed`.
  Re-running the same source file and processing version did not add
  observations; PostgreSQL reports 1,296 workforce rows, one PLFS ingestion,
  one import run, and the original 3,979 AISHE observations.
- The reproducible PDF processing CLI was rerun against the acquired report:
  validation `Passed`, 1,296 rows across 36 geography labels, and the processed
  CSV checksum was unchanged; the dataset registry retained its loaded status.
- Live API checks: `/statistics/metadata` and `/eda/workforce` returned
  HTTP 200. The default state/UT selection returned 35 rows; the All India
  selection returned the source-published LFPR 44.9%, WPR 43.5% and
  unemployment rate 3.1% for all ages/person/all areas.
- Browser verification: PLFS estimates rendered in Regional Intelligence;
  indicator, age, area, gender and geography filters updated the displayed
  results. Statistical Analysis showed the 35-state/UT descriptive rate
  distribution without population-inference claims. The Data Quality page
  showed the import lineage, 1,296 observations and
  documented-but-not-loaded microdata design fields.
- Not verified/available: unit-level PLFS files still require official NADA
  registration/login; catalog case counts and design fields are metadata, not
  locally inspected microdata. The RSE tables were not ingested, so sample
  sizes, design-adjusted uncertainty, workforce hypothesis tests, district
  employment, sector/occupation analysis and forecasting remain unavailable.
- Final Docker sync caveat: backend and migration images built successfully
  after the last processing-script change, but `docker compose up -d backend`
  failed while recreating the migration container with a Docker daemon
  `Unavailable`/EOF error. A subsequent live readiness request timed out.
  Earlier API and browser checks passed after the complete analytics build;
  final container availability is unverified until Docker Desktop recovers.
  No database reset or volume removal was run.
  event, so end-user save-dialog completion is not independently verified.
- Employment forecasts, skill-gap analytics, PLFS inference, district mapping
  and design-adjusted survey methods remain unavailable because their required
  validated data is absent.

## Current PLFS Aggregate Analytics and Deployment Check

- The processed PLFS CSV was re-profiled locally: 1,296 rows, one reference
  year (2025), 1,260 state/UT rows, 36 separately published All India rows,
  1,296 unique geography/dimension/period keys, no duplicate rows, and no
  missing values in LFPR, WPR or unemployment rate.
- The default published-rate analysis matched 35 state/UTs for the male/female
  LFPR comparison. The unweighted mean Male-minus-Female state/UT difference
  was 25.7029 percentage points; this is descriptive across state aggregates,
  not a national population estimate.
- Pearson LFPR/WPR correlation across 35 complete state/UT records was
  0.98818. The indicators are definitionally related; the correlation is
  descriptive and no p-value is reported.
- K-means clustering of the 35 state/UT records with three standardized PLFS
  rates returned a silhouette score of 0.38845 for k=3. This is exploratory
  cluster separation, not forecast accuracy, validation across years or
  evidence of causal groups. The 1.5-IQR screen flagged one value; it did not
  remove any observation.
- Complete backend suite: **80 passed**, with two existing dependency
  deprecation warnings. Workforce service/API tests cover matched comparisons,
  missing values, invalid groups, correlation calculations, clustering and
  ranking/outlier responses.
- Frontend tests: **3 passed**. Production build passed; Vite reports the
  existing Plotly-heavy JavaScript chunk at about 5.04 MB (1.56 MB gzip),
  above its 500 kB advisory threshold.
- `docker compose config --quiet`: exit code 0. Compose-published PostgreSQL,
  API and frontend ports are restricted to `127.0.0.1`; `.env` is ignored by
  `.gitignore` and was not read. Compose allows only the configured
  `http://localhost` CORS origin; no wildcard was found.
- `npm audit --omit=dev`: zero production advisories. `pip check`: no broken
  requirements. `pip-audit` is not installed, so a Python vulnerability audit
  was not completed.
- Current live check: all host ports (5432, 8000, 8080) accept TCP connections
  through `com.docker.backend`, but PostgreSQL, API health/readiness and
  frontend HTTP requests time out. Reloading the shared browser page also
  timed out before DOM content loaded.
- Docker CLI engine/service/log queries did not complete and were stopped.
  Docker Desktop `monitor.log` records repeated `HEAD /_ping` requests with
  `reading response from Docker: i/o timeout`; the Desktop UI's reported
  Running state is not evidence that these services are healthy. This points
  to a stalled Docker Desktop Engine/API-proxy or VM forwarding path. Container
  logs, migration head and backend-to-PostgreSQL connectivity could not be
  inspected while that path was unresponsive.
- The Compose healthcheck username/database match the configured values, the
  Compose file validates, the frontend uses the same-origin `/api/v1` path,
  and Nginx proxies `/api/` to the backend service. These configuration checks
  did not identify an application-level routing or CORS cause.
- Earlier database verification recorded migration `007_plfs_estimates`,
  1,296 PLFS rows and 3,979 AISHE rows. Current persistence cannot be
  reconfirmed. No restart, container recreation, migration or database write
  was attempted; the latest source changes are not live.
- Safe recovery: restart Docker Desktop's Linux engine using its normal
  **Restart** action (not Reset, Clean/Purge, or volume removal), then from
  `D:\Econexa` run `docker compose up -d --build backend frontend`. Verify
  `docker compose ps`, `/api/v1/health`, `/api/v1/ready` and
  `http://localhost:8080/`. Do not run `down -v` or remove `econexa_pgdata`.

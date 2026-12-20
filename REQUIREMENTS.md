# ECONEXA Requirements

## Functional Requirements

- Acquire official Indian government datasets only through documented source
  adapters.
- Preserve source provenance, checksums, observation periods and limitations.
- Validate CSV and Excel files for schema, missing values and duplicates.
- Provide descriptive statistics, correlations, hypothesis tests and regression.
- Compare workforce indicators by state, district, rural/urban and demographic
  group where source support exists.
- Measure validated skill gaps and explicitly label educational proxies as estimated.
- Detect linear and rank-based trends without presenting statistical baselines
  as forecasts.
- Provide limited forecasting, clustering and employment indicator regression.
- Display only processed, source-backed results in the dashboard.

## Non-Functional Requirements

- Python 3.11+.
- FastAPI REST API with Pydantic settings and OpenAPI.
- PostgreSQL with Alembic migrations.
- React/Vite frontend with responsive dark enterprise styling.
- Reproducible dependency manifests and source manifests.
- Unit and integration tests.
- Structured logging and typed error handling.
- Environment-based secrets and database configuration.
- Containerized backend and frontend deployment definitions.

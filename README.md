# ECONEXA

ECONEXA is a government-data-based India workforce and education analytics
platform. It uses a modular FastAPI/PostgreSQL backend and a React/Plotly
dashboard, with a Data Science-first approach and limited, baseline ML.

## Verified project status

- Official AISHE 2022-23 and 2023-24 reports have been downloaded, extracted,
  quality-profiled and loaded into PostgreSQL with source and import lineage.
- The last verified PostgreSQL snapshot contained 3,979 AISHE observations:
  2,971 GER and 1,008 GPI. Source quality is **Warning**; missing,
  out-of-range and duplicate records were not silently imputed or merged.
- The official MoSPI PLFS 2025 Annual Report has been acquired and processed
  into 1,296 published LFPR, WPR and unemployment-rate aggregates for 35
  state/UTs plus the separately published All India estimates. A PostgreSQL
  migration, idempotent loader, filtered EDA, matched group comparisons,
  correlation summaries, IQR diagnostics and exploratory regional clustering
  are provided.
- PLFS analyses remain descriptive source-reported aggregates. The processed
  CSV has one year, 1,296 unique keys and no missing values in the three
  indicators. Raw household/person microdata and survey-design values are not
  acquired; design-adjusted inference, district/sector employment analysis,
  historical employment forecasting and workforce hypothesis tests are not
  claimed.
- AISHE remains education-only. Its higher-education enrolment measures are
  not treated as employment outcomes, skill demand or employability. Measured
  skill-gap outputs remain unavailable without linked, validated data.
- Backend tests (`89 passed, 0 failed, 0 skipped`) and frontend tests (`10 passed`) / production build (`vite build` with React and Plotly lazy loading) pass. Docker Compose runtime verification succeeded: backend and PostgreSQL are healthy, frontend is running, database readiness is `ready / connected`, and Alembic is at `007_plfs_estimates` (head). Plotly is deferred until chart components are required. Forecasting, survey-design inference, measured skill-gap analysis and district-level workforce maps remain limited by unavailable validated external datasets; see `DATA_SOURCES.md` for requirements.

Explore the `Regional Intelligence` and `Employment Estimates` sections for PLFS
published estimates, and `Data Quality` and `Statistical Analysis` for
provenance, scope and inference limitations.

## Run locally

## Backend Setup

The backend manifest is `backend/pyproject.toml`.

```powershell
cd D:\Econexa
$env:PYTHONPATH="D:\Lib\site-packages"
python -m pip install -e ".\backend[test]"
```

For a normally configured Python installation:

```powershell
cd D:\Econexa\backend
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd D:\Econexa\frontend
npm ci
npm test
npm run build
npm run dev
```

The Vite development server proxies `/api/v1` to the FastAPI service on
`http://localhost:8000`. Configure `VITE_API_BASE_URL` only when using a
different API base.

PostgreSQL can be started with Docker Desktop:

```powershell
cd D:\Econexa
docker compose up -d postgres
cd backend
alembic -c alembic.ini upgrade head
```

## Key Documentation

- `DATA_SOURCES.md`
- `DATA_QUALITY_REPORT.md`
- `EDA_REPORT.md`
- `PROJECT_ARCHITECTURE.md`
- `REQUIREMENTS.md`
- `DATABASE_SCHEMA.md`
- `API_DOCUMENTATION.md`
- `DEVELOPMENT_ROADMAP.md`
- `TESTING.md`

## Dataset Storage

- `data/raw`: immutable downloaded source files.
- `data/processed`: derived, source-traceable analytical tables.
- `data/external`: locally supplied external reference files.
- `data/metadata/dataset_registry.json`: machine-readable acquisition registry.

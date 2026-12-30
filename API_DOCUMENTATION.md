# ECONEXA API Documentation

## Base URL

- Development: `http://localhost:8000/api/v1`

## Health

### `GET /health`

Returns application and environment status. This endpoint does not represent
database readiness or dataset availability.

Example:

```json
{
  "status": "ok",
  "app": "ECONEXA",
  "environment": "development"
}
```

### `GET /ready`

Returns database readiness. It executes `SELECT 1` against PostgreSQL.

Example:

```json
{
  "status": "ready",
  "database": "connected"
}
```

If PostgreSQL is unavailable, the endpoint returns HTTP 503.

## Dataset Imports

### `GET /data/imports`

Lists import-run lineage records.

Query parameters:

- `limit`: integer from 1 to 500; default 100.

Each record includes dataset key, source filename, checksum, validation/import
status, record/insert/reject counts, processing report and timestamps. The API
does not expose local raw-file paths.

### `GET /data/education/coverage`

Returns available geography levels, geography names, academic years and report
editions for stored education observations. Geography names coalesce
`geography_name` and `state_code`.

## Education EDA

### `GET /eda/education`

Returns filtered descriptive, distribution, time-series and IQR outlier analysis
for loaded AISHE GER or GPI observations.

Query parameters:

- `indicator`: `ger` or `gpi`; default `ger`.
- `geography`: optional geography name.
- `geography_level`: `state_or_ut` or `country`; default `state_or_ut`.
- `category`: optional `All`, `Scheduled Caste`, or `Scheduled Tribe`.
- `academic_year`: optional academic year.
- `report_edition`: `aishe-2022-23` or `aishe-2023-24`; default
  `aishe-2023-24`. Requests are scoped to one report edition to avoid pooling
  overlapping values from separate reports.
- `gender`: optional category for gender-disaggregated GER.

This endpoint remains scoped to AISHE education outcomes; PLFS workforce
estimates are served separately and are not combined with education records.

### `GET /eda/workforce`

Returns filtered, published PLFS 2025 LFPR, WPR or unemployment-rate estimates.
The source-reported values are aggregate rates, not individual records.

Query parameters:

- `indicator`: `lfpr`, `wpr` or `unemployment_rate`; default `lfpr`.
- `period`: currently only `2025` is loaded; default `2025`. Other periods are
  rejected until compatible published estimates are added.
- `age_group`: available PLFS report group; default `all ages`.
- `rural_urban`: `all`, `rural` or `urban`; default `all`.
- `gender`: `person`, `female` or `male`; default `person`.
- `geography_level`: `state_or_ut` or `country`; default `state_or_ut`.
- `geography`: optional state/UT name or official state code.
- `limit`: 1–200; default 100. `offset`: non-negative; default 0.

The response includes the selected value/unit, source URL, reference period,
filters, pagination counts (including missing selected indicators), records and
descriptive statistics across all valid filtered geographic rates. This mean is
unweighted across geographies and is not a national population estimate. It
also includes tied low-to-high/high-to-low ranks for complete state/UT
distributions and an IQR outlier screen; flagged values remain in the output.
It reports source-published estimates; ECONEXA does not recalculate survey
weights. Sample sizes, district/sector breakdowns and design-adjusted
uncertainty are not available in the imported tables.

### `GET /eda/workforce/comparison`

Returns matched state/UT aggregate differences between two groups for LFPR,
WPR or unemployment rate. Supported dimensions are `gender`, `rural_urban` and
`age_group`. Provide `first_group` and `second_group`; they must be different
categories supported by the selected dimension. Only the loaded period `2025`
is accepted.
The non-compared dimensions may be fixed with `age_group`, `rural_urban` and
`gender`; the compared dimension is ignored as a filter.

The response includes each geography's two published rates, their difference
in percentage points (first minus second), missing/unmatched geography
accounting and descriptive summaries. These are aggregate comparisons only:
the endpoint deliberately returns no p-value, confidence interval or
population-level inference because survey design values and design-adjusted
variances are unavailable.

### `GET /eda/workforce/relationships`

Returns Pearson and Spearman correlation matrices among LFPR, WPR and
unemployment rate across complete state/UT aggregates for the loaded 2025
age, area and gender filters. Missing values are counted and not imputed. No
correlation p-values are reported. The indicators are definitionally related,
and results are unweighted geographic associations, not independent evidence
or causal effects.

### `GET /eda/workforce/clusters`

Runs reproducible K-means clustering (`random_state=42`) on standardized LFPR,
WPR and unemployment-rate values for state/UT estimates. `cluster_count` is
limited to 2–6 (default 3); available filters are the loaded `period` 2025, `age_group`,
`rural_urban` and `gender`. Results include assignments, per-cluster mean
profiles (`cluster_profiles`), silhouette score, Davies-Bouldin index and
Calinski-Harabasz index.
Clusters are exploratory similarity groups, not rankings, forecasts or
causal categories. A single annual cross-section prevents temporal stability
validation.

## Historical PLFS API Data

### `GET /eda/plfs-historical/metadata`

Returns available `indicator_code`, `year_type`, `year`, and `state` values
from `plfs_published_estimates`, together with total, numeric and SQL `NULL`
observation counts.

### `GET /eda/plfs-historical`

Returns filtered, paginated source-published MoSPI PLFS API estimates (e.g.,
Agriculture Year `2023-24`, `5,139` records: `5,094` numeric and `45` `null`).
`null` values are preserved as JSON `null` and Agriculture Year observations
are kept explicitly separate from the revamped Calendar Year `2025` PLFS
methodology.

## Statistical Analysis

### `GET /statistics/metadata`

Returns the actual education indicators and report editions, PLFS aggregate
row count/reference periods/dimensions, database-backed `forecasting` and
`skill_gap` readiness metadata, and survey-design metadata. PLFS
estimates are source-reported aggregates; unit-level microdata and design
variable values are not loaded. The design variable names are documented from
official PLFS catalogue/layout materials.

### `GET /statistics/education/descriptive`

Returns a descriptive summary and a Student-t mean interval for one selected
AISHE indicator and comparable geography level.

Query parameters:

- `indicator`: `ger` or `gpi`; default `ger`.
- `report_edition`: `aishe-2022-23` or `aishe-2023-24`; default `aishe-2023-24`.
- `academic_year`: default `2023-24`.
- `category`: default `All`.
- `geography_level`: `state_or_ut` or `country`; default `state_or_ut`.
- `geography`: optional single geography.
- `gender`: optional GER gender group; default `Both`. GPI is not gender-filtered.
- `confidence`: confidence level strictly between 0 and 1; default `0.95`.

The summary includes finite-value count, missing/non-finite counts, mean,
median, mode when repeated, sample variance and standard deviation, range,
quartiles, IQR, coefficient of variation, percentiles, skewness and kurtosis.
The interval is explicitly labeled IID-model-based; it is not design-adjusted
and does not support population inference for the observed state/UT values.

### `GET /statistics/education/distribution`

Returns a NumPy histogram and quartiles for a single edition, year, category,
geography level and (for GER) gender. `bins` is bounded from 1 to 50.
`geography` is optional. No additional distributional outlier filtering is
applied.

### `GET /statistics/education/frequencies`

Returns source-row frequency counts by AISHE category and, for GER, gender.
Counts are restricted to one report edition, academic year and geography
level, with an optional geography filter. They represent extracted table rows,
not student/enrolment counts or population weights.

### `GET /statistics/education/regional`

Returns source-reported geography values for the same filters, sorted by
indicator value. `geography` is optional. `limit` is 1–100 (default 50);
`offset` is non-negative.
This is a descriptive comparison, not a causal or sampling-based result.

### `GET /statistics/education/associations`

Returns matched-geography Pearson and Spearman associations between AISHE GER
and GPI, plus an exploratory one-predictor OLS model (GER outcome, GPI
predictor), confidence intervals and residual diagnostics. GER and GPI have
different units and definitions; the result is education-indicator
association, not workforce regression or a causal estimate.

Parameters: `report_edition`, `academic_year`, `category`,
`geography_level` (`state_or_ut` or `country`) and `confidence` (0–1,
exclusive; default 0.95). Unmatched geographies are counted and excluded only
from the explicitly matched analysis; duplicate geography keys return HTTP
409 rather than being aggregated. Invalid or insufficient matched data returns
HTTP 422. Geographic independence is unverified and no survey-design
adjustment is available. Pearson, Spearman and OLS p-values are unadjusted.

### `GET /statistics/education/comparison`

Returns the paired Female-minus-Male GER difference across matched geographies,
including H0/H1, standard error, a t-based interval, paired t statistic and
p-value, Cohen's dz, matched sample size, and a Shapiro-Wilk diagnostic for the
paired differences. `alpha` defaults to 0.05; the legacy `confidence` parameter
defaults to 0.95 and determines alpha unless `alpha` is supplied. This is an
exploratory geography-level model, not population-level evidence. State/UT
independence and normality cannot be guaranteed, and no survey-design
adjustment is possible. Only one contrast is evaluated per request; repeated
separate requests are not multiplicity-corrected.

## Hypothesis Testing

### `GET /hypothesis-tests`

Lists supported and unavailable hypotheses, whether workforce observations
exist, the default alpha, and survey-design availability. AISHE GER comparisons
are supported. Published PLFS state/UT aggregate rates are available, but
workforce hypothesis tests remain unavailable: unit-level records, design
weights/strata/PSU values and design-adjusted uncertainty are not loaded.
Descriptive PLFS group comparisons, correlations and exploratory clusters are
available under the `/eda/workforce/*` endpoints above.

### `GET /hypothesis-tests/education/categories`

Runs a Friedman repeated-measures test for GER across the AISHE `All`,
`Scheduled Caste`, and `Scheduled Tribe` categories, using matched
state/UT (or country) aggregates for one report edition and academic year.
Available two-sided Wilcoxon signed-rank post-hoc contrasts use
Holm–Bonferroni-adjusted p-values. Rows are matched by geography; duplicates
are rejected rather than silently aggregated.

Parameters: `report_edition` (default `aishe-2023-24`),
`academic_year` (default `2023-24`), `geography_level` (`state_or_ut` or
`country`, default `state_or_ut`), and `alpha` (strictly between 0 and 1,
default 0.05).

### `GET /hypothesis-tests/education/periods`

Runs the same repeated-measures framework across academic years within one
AISHE report edition, category and gender. At least three comparable academic
years are required. Years are never pooled across report editions.

Parameters: `report_edition` (default `aishe-2023-24`), `category` (default
`All`), `gender` (`Both`, `Female` or `Male`, default `Both`),
`geography_level` (default `state_or_ut`), and `alpha` (default 0.05).

Both rank-based endpoints report complete-block counts, missing values by
group, omnibus statistic/degrees of freedom/p-value, Kendall's W, post-hoc
effect sizes, adjusted and raw p-values, assumptions, and limitations.
The Friedman omnibus result has no confidence interval. Pairwise median
differences include an exact distribution-free order-statistic interval when
the requested coverage is attainable; these intervals are unadjusted for
multiple comparisons and are not survey-design intervals. Wilcoxon
signed-rank symmetry is not assessed; state/UT independence is unverified.
Results are exploratory comparisons of aggregate AISHE geography values, not
survey-adjusted or nationally representative inference. Statistical
significance does not imply practical importance or causation. Holm correction
is limited to the pairwise family within a response; separate hypotheses or
API calls are not globally adjusted.

Descriptive LFPR, WPR, unemployment, gender, rural/urban, age and regional
comparisons are available from the published PLFS 2025 tables. Workforce
hypothesis tests, survey-design inference, historical workforce trends,
sector/occupation and district analysis, and education-to-employment matching
remain unavailable: microdata/design values and compatible observations are
not loaded. AISHE geography labels are retained as extracted; the previously
observed ambiguous/fragmented Dadra and Nagar Haveli–Daman and Diu labels are
not silently merged and remain a source-quality limitation.

## Dashboard modules and exports

The React dashboard's Regional Intelligence, Education & Skills, Employment
Trends, Statistical Analysis, Forecasting and Data Quality views consume the
API endpoints described above. Their filters are restricted to available AISHE
editions, periods, categories, indicators and geography levels. Employment and
forecasting views explicitly report unavailable data rather than substituting
education indicators. CSV exports use the current regional result or import
lineage; Print / Save PDF invokes the browser print workflow.

## Data Sources

### `GET /sources`

Lists registered official data-source metadata.

Query parameters:

- `limit`: integer from 1 to 500; default 100.

The endpoint returns an empty list until source records are inserted through an
approved migration or acquisition workflow. In the current seeded database,
migration `002_sources` registers five source records, including source status
and official portal metadata; blocked sources are marked explicitly.

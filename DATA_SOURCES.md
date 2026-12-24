# ECONEXA Data Sources

This register records official sources and distinguishes acquired publications
from unit-level files that remain access-controlled or unacquired.

## Verification Status Legend

- **Verified portal**: The official website or catalog was reachable and its
  purpose was confirmed.
- **Candidate resource**: An official resource was identified, but its schema,
  file format, terms, and quality checks still require direct inspection.
- **Access blocked**: Automated verification returned an access-control or
  gateway response. The source remains for later manual review if appropriate.

## 1. Periodic Labour Force Survey (PLFS)

- **Publisher**: National Statistical Office, Ministry of Statistics and
  Programme Implementation, Government of India.
- **Official portal**:
  [MoSPI microdata catalog](https://microdata.gov.in/NADA/index.php/catalog/PLFS)
- **Catalog example**:
  [PLFS annual unit-level data, January-December 2025](https://microdata.gov.in/NADA/index.php/catalog/284);
  [PLFS quarterly unit-level data, April-December 2025](https://microdata.gov.in/NADA/index.php/catalog/292).
- **Status**: Official annual report acquired and processed; unit-level microdata
  remain access-controlled through the official NADA workflow.
- **Content**: Labour force participation, employment, unemployment, worker
  population, usual status, current weekly status, rural/urban status, and
  household/person characteristics.
- **Geographical coverage**: India-wide national and subnational outputs, subject
  to the sample design and the confidentiality rules in the source documentation.
- **Acquired publication**:
  [PLFS Annual Report 2025](https://www.mospi.gov.in/uploads/publications_reports/publications_reports1780040415321_0624fb13-fb47-40bc-b470-7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf).
  MoSPI publication date: 2026-03-27; reference period: January-December 2025.
- **Extracted variables**: Published LFPR, Worker Population Ratio (WPR), and
  unemployment rate, each reported as a percentage by age group, rural/urban
  area and gender. Source tables 16.0, 17.0 and 18.0 (report pages 142-155).
- **Geographical coverage in the extracted tables**: 35 published states/UTs
  plus the separately reported All India estimates. Chandigarh is not reported
  in these tables. District-level estimates are not present in the extracted
  tables.
- **Survey methodology and coverage**: The official catalog describes a
  stratified multistage rotational-panel survey, with selected households
  visited in four consecutive months and a two-year frame-rotation period. It
  reports 22,594 FSUs, 270,472 households and 1,148,634 persons surveyed for
  2025. Catalog coverage is the Indian Union, excluding extremely difficult
  to access villages in Andaman and Nicobar Islands.
- **2025 design note**: The official catalog states that the PLFS sampling
  methodology was revamped beginning January 2025. ECONEXA does not join these
  2025 values to earlier-period estimates or present a historical trend from
  this single-year extract.
- **Expected publication period**: Annual and quarterly releases. The catalog
  also exposes monthly and calendar-year files for suitable periods.
- **Update frequency**: Monthly/quarterly for suitable reporting periods and
  annual for the main annual estimates.
- **Data format acquired**: Official PDF report and public support documents
  (README, data layout, basic-strata, state-code and district-code files).
- **Processed observations**: 1,296 source-reported aggregate rows; all three
  rates are present and within 0-100%, with no duplicate analytical keys.
  These rows are published estimates, not sampled people or households.
- **Processed columns/types**: `source_id`, `reference_period`,
  `geography_name`, `geography_level`, `age_group`, `rural_urban`, `gender`,
  `period` and `unit` are strings; `state_code` is a nullable string; the LFPR,
  WPR and unemployment-rate columns are numeric percentages; source-page
  columns are integers.
- **Unit-level file status**: Household/person microdata were not downloaded.
  The catalog metadata reports 270,472 household cases (`CHHV1.txt`) and
  1,148,634 person cases (`CPERV1.txt`); these are catalog counts, not locally
  verified raw-file counts. First-visit fixed-width layouts are documented as
  218 and 371 data bytes per record respectively.
- **Survey-design fields documented in official materials**: Weight `mult`
  (final weight `MULT/100` per README), strata `bstrm`, `strm`, `sstrm`, `sss`,
  PSU/FSU `mfsu`, household identifier `ssu`, and design/variance fields
  `zst`, `nsc`, `caph`, `smallh`. These names were verified in catalog/layout
  documents, not in locally acquired microdata records. None of their values
  are loaded into ECONEXA.
- **Quality status**: Published estimates pass schema, range, geography and
  duplicate checks. No reweighting, standard errors or survey-design tests are
  calculated from these aggregates. Missing values are retained if present.
- **Licence/access**: The report is public. Unit-level files require registration
  and login through the official NADA “Get Microdata” process and are subject
  to the portal's terms; no access restriction was bypassed.
- **Verified acquisition instructions for microdata**: Open the 2025 annual
  catalog item (284), register/sign in to NADA, request the files through its
  “Get Microdata” workflow and comply with the displayed terms. Download the
  household/person data together with the README, layout and codebooks; then
  profile the actual files before enabling person-level or design-adjusted
  analysis. Do not substitute catalog case counts for downloaded-file counts.
- **Limitations**:
  - Survey geography and sample sufficiency differ by indicator and period.
  - Comparison across questionnaire revisions requires documented version checks.
  - Raw unit-level records must not be presented as complete population counts.
  - Reported estimates do not expose respondent counts or design-adjusted
    uncertainty in the imported tables; use the official report for its published
    precision information.

## 2. Census of India

- **Publisher**: Office of the Registrar General and Census Commissioner,
  Ministry of Home Affairs, Government of India.
- **Official portal**:
  [Census of India](https://censusindia.gov.in/census.website/)
- **Official census tables**:
  [Census tables](https://censusindia.gov.in/census.website/data/census-tables)
- **Status**: Verified portal; candidate historical tables.
- **Content**: Population, education, workforce, demographics, and
  rural/urban/geographical indicators in published Census table series.
- **Geographical coverage**: India, state, district, and lower levels in
  published tables where a valid Census table exists.
- **Expected publication period**: Decennial.
- **Update frequency**: Decennial. Census 2027 was indicated on the portal;
  no 2027 workforce results should be inferred before an official release.
- **Data format**: Excel tables; the portal also references an API and Census
  Digital Library for supported material.
- **Columns and types**: Not yet inspected.
- **Missing values**: Not yet measured.
- **Duplicate detection**: Not yet measured.
- **Quality status**: Only official 2011 tables or explicitly released tables
  should be used for a 2011 baseline.
- **Limitations**:
  - Census 2011 cannot be presented as current workforce evidence.
  - State and district boundaries must be matched to the Census year.
  - Table layouts differ across series and publication periods.
  - The Census Digital Library API was not tested; no API endpoint is assumed
    functional.

## 3. All India Survey on Higher Education (AISHE)

- **Publisher**: Ministry of Education, Government of India.
- **Official portal**: [AISHE](https://aishe.gov.in/)
- **Reports index**:
  [AISHE Final Reports](https://aishe.gov.in/aishe-final-report/)
- **Status**: Verified official report portal; 2022-23 and 2023-24 reports
  acquired. Selected tables were extracted, quality-profiled and loaded into
  PostgreSQL.
- **Content**: Higher-education institutions, student enrolment, programmes,
  disciplines, qualifications, gross enrolment indicators, gender parity,
  infrastructure, and finance.
- **Geographical coverage**: Institution, state/union territory, and national
  aggregates, subject to the report table.
- **Publication period**: Academic year; the portal lists 2023-24 and 2022-23
  final report resources and earlier reports.
- **Update frequency**: Annual.
- **Data format**: Acquired official PDF reports; selected derived long tables
  are stored under `data/processed`.
- **Inspected fields**: geography, geography level, academic year, category,
  gender where available, GER, GPI and report edition.
- **Quality status**: Warning. Missing and out-of-range rows were rejected or
  retained as missing according to pipeline checks; import lineage records
  inserted and rejected counts. See `DATA_QUALITY_REPORT.md`.
- **Limitations**:
  - AISHE measures education supply, not actual skill demand or employment.
  - Institution coverage and reporting completeness require report-level review.
  - Qualification-to-occupation conclusions require joining with compatible
    labour-market evidence and must not be inferred from enrolment alone.

## 4. MoSPI Central Data Catalog

- **Publisher**: National Statistical Office, Ministry of Statistics and
  Programme Implementation.
- **Official portal**:
  [MoSPI/NADA Central Data Catalog](https://microdata.gov.in/NADA/index.php/catalog)
- **Status**: Verified portal.
- **Role**: Primary discovery mechanism for NSO statistical surveys and official
  unit-level microdata.
- **Supporting official candidates**:
  - Annual Survey of Industries.
  - Annual Survey of Unincorporated Sector Enterprises.
- **Content**: Survey-specific industrial, enterprise, employment, expenditure,
  and household information.
- **Update frequency**: Survey-specific.
- **Quality status**: Each survey requires a separate source manifest and
  documentation review before use.
- **Limitations**: Catalog entries can change; exact periods, confidentiality
  rules, sample weights, and files must be taken from the linked study metadata.

## 5. data.gov.in

- **Publisher**: Government of India open-government-data portal.
- **Official portal**: [data.gov.in](https://www.data.gov.in/)
- **Status**: Access blocked during automated verification.
- **Role**: Secondary discovery source for downloadable official datasets.
- **Limitations**:
  - Automated fetch returned HTTP 403, so no resource URL or API has been
    validated for ECONEXA.
  - A resource must not be added until the resource page, download endpoint,
    API terms, update cadence, publisher, and schema are verified.
  - data.gov.in API functionality must be tested explicitly; no existing or
    future API key is documented in source code.

## 6. Ministry of Skill Development and Entrepreneurship / NCVET

- **Publisher**: Ministry of Skill Development and Entrepreneurship.
- **Official portal**:
  [MSDE](https://www.msde.gov.in/)
- **Status**: Access blocked during automated verification.
- **Role**: Potential source for skill-development programmes and institutional
  or workforce-supply information.
- **Limitations**:
  - No usable resource, schema, or update frequency was validated.
  - No skill-demand or skill-gap claim should be derived until direct official
    programme documentation and validated occupation/skill tables are available.
  - Private job-market datasets are not acceptable as the analytical foundation.

## Candidate Source Selection

The initial core source set is:

1. **PLFS** for employment, unemployment, labour-force participation, and
   demographic/sectoral analysis.
2. **Census 2011** as a documented historical population and workforce baseline,
   not as a current estimate.
3. **AISHE** for higher-education supply, enrolment, discipline, and qualification
   context.
4. **MoSPI survey catalog** for additional official statistical evidence.

## Required Inspections Before Acquisition

For each downloaded resource, implementation must record:

- Official publisher and canonical source URL.
- Publication period and observation period.
- Geographic coverage and reporting level.
- File format and exact filename.
- SHA-256 checksum.
- Acquisition timestamp.
- Column names and detected data types.
- Missing-value counts and percentages.
- Duplicate keys or duplicate rows.
- Survey weights and sampling notes.
- Update frequency.
- License or reuse terms where published.
- Known limitations and compatibility issues.
- Whether missingness or imputation rules were applied.

## Acquisition and processing status

The acquisition pipeline can read verified local CSV and Excel files, calculate
SHA-256 checksums, normalize selected column names and trim string values, and
produce missing-value, duplicate-row, data-type, and duplicate-key quality
reports. It does not infer a source schema, download a dataset without an
explicit manifest, or present synthetic values as official data.

The current AISHE PDF acquisition and selected-table processing status is
recorded in `data/metadata/dataset_registry.json`; the raw PDFs remain
unchanged. This registry's `status` denotes acquisition, while
`processing_status` records subsequent extraction and loading.

## Measured versus Estimated Skill Gaps

A **measured skill gap** requires direct, compatible official evidence connecting
qualification or skill supply to a labour-market requirement. A proxy derived
from educational enrolment and unemployment may be reported only as an
**estimated indicator**, with methodology and uncertainty clearly displayed.
No measured skill-gap label will be invented from unconnected datasets.

## Phase 15 Downloaded Dataset Catalog

| Source ID | Dataset title | Official source | Direct URL | Reference period | Geography | Format | Status | Size | SHA-256 |
|---|---|---|---|---|---|---|---|---:|---|
| `aishe-2023-24` | AISHE Final Report 2023-24 | Ministry of Education, Government of India | https://cdnbbsr.s3waas.gov.in/s392049debbe566ca5782a3045cf300a3c/uploads/2026/07/202607131602421770.pdf | Academic year 2023-24 | India; reporting tables vary | PDF | Downloaded, selected tables extracted/profiled; 2,002 observations loaded with Warning quality | 3,924,015 bytes | `2f99b6cfd00c1131620be85f41ed3f57a433b81cb0ce0906dbf5ac11874b7fa9` |
| `aishe-2022-23` | AISHE Final Report 2022-23 | Ministry of Education, Government of India | https://cdnbbsr.s3waas.gov.in/s392049debbe566ca5782a3045cf300a3c/uploads/2026/07/20260708401535366.pdf | Academic year 2022-23 | India; reporting tables vary | PDF | Downloaded, selected tables extracted/profiled; 1,977 observations loaded with Warning quality | 7,504,270 bytes | `ce8b442ce7cf55d10d0167235cdff0d4a2a27a75e30a515660704c2eb0c0ac9b` |

The checksum value for 2023-24 must be treated as source-registry truth; it was
verified independently as `2f99b6cfd00c1131620be85f41ed3f57a433b81cb0ce0906dbf5ac11874b7fa9`.

### Downloaded AISHE limitations

- Only selected PDF tables have been extracted; the full reports are not
  normalized into a complete dataset.
- Extraction and source data quality remain Warning; quality notes and rejected
  counts must accompany analyses.
- At the pre-PLFS snapshot, the database had 3,979 observations (2,971 GER;
  1,008 GPI) across two report editions. Observations are education aggregates,
  not individual records or population-weighted estimates.
- AISHE does not establish employment demand, employability or a measured
  skill gap.

### Unavailable or blocked sources

#### PLFS unit-level microdata and acquired annual report

- **Status:** Annual report acquired and its state/UT aggregate tables loaded;
  unit-level microdata are not acquired.
- **Catalog URLs:** [Annual 2025 microdata, catalog 284](https://microdata.gov.in/NADA/index.php/catalog/284)
  and [quarterly 2025 microdata, catalog 292](https://microdata.gov.in/NADA/index.php/catalog/292).
- **Access limitation:** Microdata download pages require official
  registration/login and completion of the NADA “Get Microdata” process.
- **Result:** The official MoSPI report is available at the URL documented in
  section 1 above. Its processed file contains 1,296 validated aggregate rows;
  no unit-level data was downloaded or claimed.

#### Census of India

- **Status:** Official Census table portal verified.
- **Official URL:** https://censusindia.gov.in/census.website/data/census-tables
- **Access limitation:** Exact downloadable table resources and their direct URLs were not verified during this phase.
- **Result:** No Census file was downloaded.

#### data.gov.in

- **Status:** Access attempt received HTTP 403.
- **Result:** No resource or API was acquired.

#### MSDE / NCVET

- **Status:** Official portal access attempt received HTTP 403.
- **Result:** No machine-readable skill-demand or occupational dataset was acquired.

## External Data Requirements Matrix

| Requirement | Present Locally | Missing Data / Fields | Official Source & Integration Requirement |
|---|---|---|---|
| **1. PLFS unit-level microdata** | Support docs (`README2025.docx`, `FV_Data_LayoutPLFS_2025.xlsx`, `Bstrm_file.xlsx`, state/district codebooks) and published 2025 aggregate PDF (`1,296` rows). | `CHHV1.txt`, `CPERV1.txt`, and values for `mult`, `bstrm`, `strm`, `sstrm`, `sss`, `mfsu`, `ssu`, `zst`, `nsc`, `caph`, `smallh`. | Register/login at MoSPI NADA Catalog 284 (`Get Microdata`); profile actual files before enabling design-adjusted inference or workforce hypothesis tests. |
| **2. Historical PLFS data (4+ periods)** | `1` annual period (`2025`, January–December 2025). | At least `3` additional comparable workforce periods. Note: PLFS methodology was revamped starting January 2025, requiring break-in-series documentation before pooling earlier years. | MoSPI/NADA PLFS annual/quarterly releases; pass chronological holdout backtesting (`min 4 periods`) before enabling forecasts. |
| **3. Education & employer demand** | AISHE 2022–23 & 2023–24 GER (`2,971` loaded) and GPI (`1,008` loaded) aggregates. | `student_count` / graduate output by discipline, `institution_count`, employer vacancies, occupation/industry demand, required skills, and linked education-to-employment records (`0` `skill_gap_observations` rows). | Extract discipline/level enrolment tables from AISHE PDFs; acquire verified official labour-demand/skill sources (MSDE/NCVET and `data.gov.in` returned HTTP `403`). |
| **4. District workforce & GIS boundaries** | `Indian_Districts_CodeName.xlsx` code-name lookup table only. | Validated district-level workforce observations (`district_code` unpopulated) and matching GIS boundary files (GeoJSON/Shapefile with boundary year). | Validated district workforce data (sample-size permitting) plus official boundary files matched by boundary year before enabling district choropleths. |

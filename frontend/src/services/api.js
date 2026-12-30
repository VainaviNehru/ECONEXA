const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "/api/v1";

export async function parseApiError(response) {
  let detail = "";
  try {
    const payload = await response.json();
    if (typeof payload?.detail === "string") {
      detail = payload.detail;
    } else if (Array.isArray(payload?.detail) && payload.detail.length > 0) {
      detail = payload.detail
        .map((item) => item?.msg || JSON.stringify(item))
        .join("; ");
    }
  } catch {
    detail = "";
  }
  return detail
    ? `API request failed (${response.status}): ${detail}`
    : `API request failed: ${response.status}`;
}

async function getJson(path) {
  const response = await fetch(`${API_BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(await parseApiError(response));
  }
  return response.json();
}

export function getHealth() {
  return getJson("/health");
}

export function getSources(limit = 100) {
  return getJson(`/sources?limit=${limit}`);
}

export function getImportRuns(limit = 100) {
  return getJson(`/data/imports?limit=${limit}`);
}

export function getEducationCoverage() {
  return getJson("/data/education/coverage");
}

export function getPlfsHistoricalMetadata() {
  return getJson("/eda/plfs-historical/metadata");
}

export function getPlfsHistoricalEstimates({
  indicatorCode,
  yearType,
  year,
  state,
  gender,
  sector,
  limit = 50,
  offset = 0,
} = {}) {
  const parameters = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  if (indicatorCode != null) parameters.set("indicator_code", String(indicatorCode));
  if (yearType) parameters.set("year_type", yearType);
  if (year) parameters.set("year", year);
  if (state) parameters.set("state", state);
  if (gender) parameters.set("gender", gender);
  if (sector) parameters.set("sector", sector);
  return getJson(`/eda/plfs-historical?${parameters.toString()}`);
}

export function getEducationEda({
  indicator = "ger",
  geography,
  geographyLevel,
  category,
  academicYear,
  reportEdition,
  gender,
} = {}) {
  const parameters = new URLSearchParams({ indicator });
  if (geography) parameters.set("geography", geography);
  if (geographyLevel) parameters.set("geography_level", geographyLevel);
  if (category) parameters.set("category", category);
  if (academicYear) parameters.set("academic_year", academicYear);
  if (reportEdition) parameters.set("report_edition", reportEdition);
  if (gender) parameters.set("gender", gender);
  return getJson(`/eda/education?${parameters.toString()}`);
}

export function getWorkforceEda({
  indicator = "lfpr",
  period = "2025",
  ageGroup = "all ages",
  ruralUrban = "all",
  gender = "person",
  geographyLevel = "state_or_ut",
  geography,
  limit = 100,
  offset = 0,
} = {}) {
  const parameters = new URLSearchParams({
    indicator,
    period,
    age_group: ageGroup,
    rural_urban: ruralUrban,
    gender,
    geography_level: geographyLevel,
    limit: String(limit),
    offset: String(offset),
  });
  if (geography) parameters.set("geography", geography);
  return getJson(`/eda/workforce?${parameters.toString()}`);
}

export function getWorkforceComparison({
  dimension = "gender",
  firstGroup = "male",
  secondGroup = "female",
  indicator = "lfpr",
  period = "2025",
  ageGroup = "all ages",
  ruralUrban = "all",
  gender = "person",
} = {}) {
  const parameters = new URLSearchParams({
    dimension,
    first_group: firstGroup,
    second_group: secondGroup,
    indicator,
    period,
    age_group: ageGroup,
    rural_urban: ruralUrban,
    gender,
  });
  return getJson(`/eda/workforce/comparison?${parameters.toString()}`);
}

export function getWorkforceRelationships({
  period = "2025",
  ageGroup = "all ages",
  ruralUrban = "all",
  gender = "person",
} = {}) {
  const parameters = new URLSearchParams({
    period,
    age_group: ageGroup,
    rural_urban: ruralUrban,
    gender,
  });
  return getJson(`/eda/workforce/relationships?${parameters.toString()}`);
}

export function getWorkforceClusters({
  period = "2025",
  ageGroup = "all ages",
  ruralUrban = "all",
  gender = "person",
  clusterCount = 3,
} = {}) {
  const parameters = new URLSearchParams({
    period,
    age_group: ageGroup,
    rural_urban: ruralUrban,
    gender,
    cluster_count: String(clusterCount),
  });
  return getJson(`/eda/workforce/clusters?${parameters.toString()}`);
}

export function getStatisticsMetadata() {
  return getJson("/statistics/metadata");
}

function educationStatisticsParameters({
  indicator = "ger",
  reportEdition,
  academicYear,
  category,
  gender,
  geography,
} = {}) {
  const parameters = new URLSearchParams({ indicator });
  if (reportEdition) parameters.set("report_edition", reportEdition);
  if (academicYear) parameters.set("academic_year", academicYear);
  if (category) parameters.set("category", category);
  if (gender && indicator === "ger") parameters.set("gender", gender);
  if (geography) parameters.set("geography", geography);
  return parameters;
}

export function getEducationStatistics(filters = {}) {
  const parameters = educationStatisticsParameters(filters);
  return getJson(`/statistics/education/descriptive?${parameters.toString()}`);
}

export function getEducationDistribution(filters = {}) {
  const parameters = educationStatisticsParameters(filters);
  return getJson(`/statistics/education/distribution?${parameters.toString()}`);
}

export function getEducationFrequencies({
  indicator = "ger",
  reportEdition,
  academicYear,
  geography,
} = {}) {
  const parameters = new URLSearchParams({ indicator });
  if (reportEdition) parameters.set("report_edition", reportEdition);
  if (academicYear) parameters.set("academic_year", academicYear);
  if (geography) parameters.set("geography", geography);
  return getJson(`/statistics/education/frequencies?${parameters.toString()}`);
}

export function getEducationRegional(filters = {}) {
  const parameters = educationStatisticsParameters(filters);
  return getJson(`/statistics/education/regional?${parameters.toString()}`);
}

export function getEducationAssociations({
  reportEdition,
  academicYear,
  category,
  geographyLevel,
  confidence,
} = {}) {
  const parameters = new URLSearchParams();
  if (reportEdition) parameters.set("report_edition", reportEdition);
  if (academicYear) parameters.set("academic_year", academicYear);
  if (category) parameters.set("category", category);
  if (geographyLevel) parameters.set("geography_level", geographyLevel);
  if (confidence != null) parameters.set("confidence", String(confidence));
  return getJson(`/statistics/education/associations?${parameters.toString()}`);
}

export function getEducationGenderComparison(filters = {}) {
  const { geography, ...comparisonFilters } = filters;
  const parameters = educationStatisticsParameters(comparisonFilters);
  return getJson(`/statistics/education/comparison?${parameters.toString()}`);
}

export function getHypothesisCatalogue() {
  return getJson("/hypothesis-tests");
}

export function runHypothesisTest(hypothesisId, filters = {}) {
  const parameters = new URLSearchParams();
  if (filters.reportEdition) parameters.set("report_edition", filters.reportEdition);
  if (filters.academicYear) parameters.set("academic_year", filters.academicYear);
  if (filters.category) parameters.set("category", filters.category);
  if (filters.gender) parameters.set("gender", filters.gender);

  const endpoints = {
    ger_category_differences: "/hypothesis-tests/education/categories",
    ger_academic_period_differences: "/hypothesis-tests/education/periods",
  };
  const endpoint = endpoints[hypothesisId];
  if (!endpoint) {
    throw new Error(`Unsupported hypothesis: ${hypothesisId}`);
  }
  return getJson(`${endpoint}?${parameters.toString()}`);
}

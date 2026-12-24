export function reconcileEducationFilters(filters, metadata) {
  const editions = metadata?.education?.report_editions || [];
  if (!editions.length) return filters;

  const edition =
    editions.find((item) => item.id === filters.reportEdition) || editions[0];
  const academicYears = edition.academic_years || [];
  const categories = edition.categories || [];
  const geographies = edition.geographies || [];
  const genders = edition.genders || [];

  const academicYear = academicYears.includes(filters.academicYear)
    ? filters.academicYear
    : academicYears[academicYears.length - 1] || "";
  const category = categories.includes(filters.category)
    ? filters.category
    : categories[0] || "";
  const geography =
    filters.geography && geographies.includes(filters.geography)
      ? filters.geography
      : "";

  let gender = filters.gender;
  if (filters.indicator === "gpi") {
    gender = "";
  } else if ("gender" in filters) {
    gender = genders.includes(filters.gender)
      ? filters.gender
      : genders.includes("Both")
        ? "Both"
        : genders[0] || "Both";
  }

  return {
    ...filters,
    reportEdition: edition.id,
    academicYear,
    category,
    ...("geography" in filters ? { geography } : {}),
    ...("gender" in filters ? { gender } : {}),
  };
}

export function isEducationFilterReady(filters, metadata) {
  const editions = metadata?.education?.report_editions || [];
  const edition = editions.find((item) => item.id === filters.reportEdition);
  if (!edition) return false;
  if (
    "academicYear" in filters &&
    filters.academicYear &&
    !edition.academic_years?.includes(filters.academicYear)
  ) {
    return false;
  }
  if (
    "category" in filters &&
    filters.category &&
    !edition.categories?.includes(filters.category)
  ) {
    return false;
  }
  return true;
}

export function formatImportRejectionSummary(imports) {
  if (!Array.isArray(imports) || imports.length === 0) {
    return [];
  }
  return imports.map((item) => {
    const reasons = item.report?.rejection_reasons || {};
    const breakdown = Object.entries(reasons)
      .map(([key, count]) => `${key.replaceAll("_", " ")}: ${count}`)
      .join(", ");
    return {
      id: item.id,
      datasetKey: item.dataset_key,
      validationStatus: item.validation_status,
      insertedCount: item.inserted_count,
      rejectedCount: item.rejected_count,
      breakdown,
    };
  });
}

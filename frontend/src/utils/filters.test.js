import { describe, expect, it } from "vitest";
import {
  formatImportRejectionSummary,
  isEducationFilterReady,
  reconcileEducationFilters,
} from "./filters";

const sampleMetadata = {
  education: {
    report_editions: [
      {
        id: "aishe-2022-23",
        academic_years: ["2018-19", "2022-23"],
        categories: ["All", "Scheduled Caste"],
        genders: ["Both", "Female", "Male"],
        geographies: ["Kerala", "Delhi"],
      },
      {
        id: "aishe-2023-24",
        academic_years: ["2019-20", "2023-24"],
        categories: ["All", "Scheduled Caste", "Scheduled Tribe"],
        genders: ["Both", "Female", "Male"],
        geographies: ["Kerala"],
      },
    ],
  },
};

describe("reconcileEducationFilters", () => {
  it("updates academicYear and clears unavailable geography when switching editions", () => {
    const reconciled = reconcileEducationFilters(
      {
        indicator: "ger",
        reportEdition: "aishe-2022-23",
        academicYear: "2023-24",
        category: "Scheduled Tribe",
        gender: "Both",
        geography: "Unknown State",
      },
      sampleMetadata,
    );

    expect(reconciled).toEqual({
      indicator: "ger",
      reportEdition: "aishe-2022-23",
      academicYear: "2022-23",
      category: "All",
      gender: "Both",
      geography: "",
    });
  });

  it("clears gender when indicator is gpi", () => {
    const reconciled = reconcileEducationFilters(
      {
        indicator: "gpi",
        reportEdition: "aishe-2023-24",
        academicYear: "2023-24",
        category: "All",
        gender: "Both",
      },
      sampleMetadata,
    );

    expect(reconciled.gender).toBe("");
  });
});

describe("isEducationFilterReady", () => {
  it("returns false for mismatched edition and academicYear pairs", () => {
    expect(
      isEducationFilterReady(
        {
          reportEdition: "aishe-2022-23",
          academicYear: "2023-24",
          category: "All",
        },
        sampleMetadata,
      ),
    ).toBe(false);

    expect(
      isEducationFilterReady(
        {
          reportEdition: "aishe-2022-23",
          academicYear: "2022-23",
          category: "All",
        },
        sampleMetadata,
      ),
    ).toBe(true);
  });
});

describe("formatImportRejectionSummary", () => {
  it("formats rejection reasons from database import run payloads", () => {
    const summary = formatImportRejectionSummary([
      {
        id: "1",
        dataset_key: "aishe-ger",
        validation_status: "warning",
        inserted_count: 2971,
        rejected_count: 341,
        report: { rejection_reasons: { missing_ger: 283, invalid_ger: 49, duplicate_key: 9 } },
      },
    ]);

    expect(summary).toEqual([
      {
        id: "1",
        datasetKey: "aishe-ger",
        validationStatus: "warning",
        insertedCount: 2971,
        rejectedCount: 341,
        breakdown: "missing ger: 283, invalid ger: 49, duplicate key: 9",
      },
    ]);
  });
});

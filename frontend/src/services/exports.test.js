import { describe, expect, it } from "vitest";
import { serializeCsv } from "./exports";

describe("serializeCsv", () => {
  it("serializes columns, quoted values and missing cells", () => {
    expect(serializeCsv([
      { geography: "A, State", value: 12.5 },
      { geography: 'B "State"', value: null },
    ])).toBe(
      '"geography","value"\r\n"A, State","12.5"\r\n"B ""State""",""',
    );
  });

  it("prefixes formula-like text without altering numeric values", () => {
    expect(serializeCsv([{ label: " =SUM(A1:A2)", value: -2 }])).toBe(
      '"label","value"\r\n"\' =SUM(A1:A2)","-2"',
    );
  });

  it("returns an empty string for an empty export", () => {
    expect(serializeCsv([])).toBe("");
  });
});

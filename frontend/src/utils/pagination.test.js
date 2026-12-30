import { describe, expect, it } from "vitest";
import { formatPlfsValue, getPaginationState } from "./pagination";

describe("getPaginationState", () => {
  it("enables Next and disables Previous on first page of 5,139 rows", () => {
    const state = getPaginationState({ offset: 0, pageSize: 50, total: 5139, returnedCount: 50 });
    expect(state.canPrev).toBe(false);
    expect(state.canNext).toBe(true);
    expect(state.currentPage).toBe(1);
    expect(state.totalPages).toBe(103);
    expect(state.rangeStart).toBe(1);
    expect(state.rangeEnd).toBe(50);
    expect(state.nextOffset).toBe(50);
  });

  it("enables both Previous and Next on middle page", () => {
    const state = getPaginationState({ offset: 50, pageSize: 50, total: 5139, returnedCount: 50 });
    expect(state.canPrev).toBe(true);
    expect(state.canNext).toBe(true);
    expect(state.currentPage).toBe(2);
    expect(state.prevOffset).toBe(0);
    expect(state.nextOffset).toBe(100);
  });

  it("disables Next on the final page", () => {
    const state = getPaginationState({ offset: 5100, pageSize: 50, total: 5139, returnedCount: 39 });
    expect(state.canPrev).toBe(true);
    expect(state.canNext).toBe(false);
    expect(state.currentPage).toBe(103);
    expect(state.rangeStart).toBe(5101);
    expect(state.rangeEnd).toBe(5139);
  });

  it("handles empty filtered result cleanly", () => {
    const state = getPaginationState({ offset: 0, pageSize: 50, total: 0, returnedCount: 0 });
    expect(state.canPrev).toBe(false);
    expect(state.canNext).toBe(false);
    expect(state.rangeStart).toBe(0);
    expect(state.rangeEnd).toBe(0);
  });
});

describe("formatPlfsValue", () => {
  it("renders null as explicit NULL marker and never converts to zero", () => {
    expect(formatPlfsValue(null)).toBe("NULL (source-missing)");
    expect(formatPlfsValue(undefined)).toBe("NULL (source-missing)");
    expect(formatPlfsValue(0)).toBe("0.0");
    expect(formatPlfsValue(65.1)).toBe("65.1");
  });
});

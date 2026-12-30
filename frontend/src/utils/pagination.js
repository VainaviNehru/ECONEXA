export function getPaginationState({ offset = 0, pageSize = 50, total = 0, returnedCount = 0 } = {}) {
  const safePageSize = Math.max(1, Number(pageSize) || 50);
  const safeTotal = Math.max(0, Number(total) || 0);
  const safeOffset = Math.max(0, Number(offset) || 0);
  const totalPages = safeTotal === 0 ? 1 : Math.ceil(safeTotal / safePageSize);
  const currentPage = Math.min(totalPages, Math.floor(safeOffset / safePageSize) + 1);
  const canPrev = safeOffset > 0;
  const canNext = safeOffset + safePageSize < safeTotal;
  const rangeStart = safeTotal === 0 || returnedCount === 0 ? 0 : safeOffset + 1;
  const rangeEnd = safeTotal === 0 || returnedCount === 0 ? 0 : Math.min(safeTotal, safeOffset + returnedCount);
  const prevOffset = Math.max(0, safeOffset - safePageSize);
  const nextOffset = canNext ? safeOffset + safePageSize : safeOffset;

  return {
    safeOffset,
    safeTotal,
    totalPages,
    currentPage,
    canPrev,
    canNext,
    rangeStart,
    rangeEnd,
    prevOffset,
    nextOffset,
  };
}

export function formatPlfsValue(value) {
  if (value === null || value === undefined) return "NULL (source-missing)";
  const numeric = Number(value);
  return Number.isFinite(numeric) ? numeric.toFixed(1) : "NULL (source-missing)";
}

import { describe, expect, it } from "vitest";
import { parseApiError } from "./api";

describe("parseApiError", () => {
  it("extracts string detail messages from FastAPI error responses", async () => {
    const response = new Response(
      JSON.stringify({ detail: "At least three comparable academic years are required" }),
      { status: 422, headers: { "Content-Type": "application/json" } },
    );

    await expect(parseApiError(response)).resolves.toBe(
      "API request failed (422): At least three comparable academic years are required",
    );
  });

  it("extracts validation error arrays from 422 payloads", async () => {
    const response = new Response(
      JSON.stringify({ detail: [{ msg: "Input should be greater than 0" }] }),
      { status: 422, headers: { "Content-Type": "application/json" } },
    );

    await expect(parseApiError(response)).resolves.toBe(
      "API request failed (422): Input should be greater than 0",
    );
  });

  it("falls back to status code for non-JSON error responses", async () => {
    const response = new Response("Bad Gateway", { status: 502 });

    await expect(parseApiError(response)).resolves.toBe("API request failed: 502");
  });
});

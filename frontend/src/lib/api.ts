import type { HealthResponse } from "@/types/health";

// Browser-reachable API base URL, inlined at build time from NEXT_PUBLIC_API_URL.
// The fallback keeps local `next dev` working without a configured env.
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** Error type for all API client calls, carrying an optional HTTP status. */
export class ApiError extends Error {
  readonly status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/**
 * Fetch service health. The endpoint intentionally returns 200 (healthy) or 503 (degraded)
 * with the same JSON body, so both are treated as valid payloads rather than thrown errors;
 * only an unreachable API or an unexpected status raises.
 */
export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/health`, { signal, cache: "no-store" });
  } catch {
    throw new ApiError("Unable to reach the API.");
  }

  if (response.status !== 200 && response.status !== 503) {
    throw new ApiError(`Unexpected response from the API (${response.status}).`, response.status);
  }

  return (await response.json()) as HealthResponse;
}

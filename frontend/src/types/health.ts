// Mirrors the backend `HealthResponse` (app/api/routes/health.py). Kept in sync by hand;
// a generated OpenAPI client is a reasonable later enhancement (noted in the README).

export type DependencyStatus = "ok" | "error";
export type ServiceStatus = "healthy" | "degraded";

export interface HealthResponse {
  status: ServiceStatus;
  database: DependencyStatus;
  pgvector: DependencyStatus;
}

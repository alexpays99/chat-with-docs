// Mirrors the backend `HealthResponse` (app/api/routes/health.py), kept in sync by hand.

export type DependencyStatus = "ok" | "error";
export type ServiceStatus = "healthy" | "degraded";

export interface HealthResponse {
  status: ServiceStatus;
  database: DependencyStatus;
  pgvector: DependencyStatus;
}

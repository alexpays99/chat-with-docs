// Mirrors the backend `HealthResponse` (app/api/routes/health.py), kept in sync by hand.

export enum DependencyStatus {
  Ok = "ok",
  Error = "error",
}

export enum ServiceStatus {
  Healthy = "healthy",
  Degraded = "degraded",
}

export interface HealthResponse {
  status: ServiceStatus;
  database: DependencyStatus;
  pgvector: DependencyStatus;
}

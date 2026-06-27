// Single typed source of runtime configuration, read once from the environment —
// the rest of the app reads `config`, never `process.env` directly.

export interface AppConfig {
  apiBaseUrl: string;
}

// NEXT_PUBLIC_* is inlined into the client bundle at build time; the fallback keeps
// local `next dev` working without an explicit env var.
export const config: AppConfig = {
  apiBaseUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
};

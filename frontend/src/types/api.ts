// Mirrors the backend response models (app/api/schemas.py). Kept in sync by hand.

export enum DocumentStatus {
  Processing = "processing",
  Ready = "ready",
  Failed = "failed",
}

export interface DocumentResponse {
  id: string;
  filename: string;
  content_type: string;
  byte_size: number;
  status: DocumentStatus;
  chunk_count: number;
  created_at: string;
}

export interface SourceRef {
  filename: string;
  page: number | null;
  section: string | null;
}

export interface Source {
  citation: number;
  score: number;
  content: string;
  source: SourceRef;
  chunk_id: string;
}

// SSE payloads streamed by POST /chat/stream.
export type ChatPayload =
  | { type: "sources"; sources: Source[] }
  | { type: "token"; text: string }
  | { type: "done"; grounded: boolean; citations: { valid: number[]; invalid: number[] } }
  | { type: "error"; message: string };

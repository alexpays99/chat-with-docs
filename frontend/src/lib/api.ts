import { config } from "@/lib/config";
import type { ChatPayload, DocumentResponse, Source } from "@/types/api";
import type { HealthResponse } from "@/types/health";

/** Error type for all API client calls, carrying an optional HTTP status. */
export class ApiError extends Error {
  readonly status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function errorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const data = (await response.json()) as { error?: { message?: string } };
    return data.error?.message ?? fallback;
  } catch {
    return fallback;
  }
}

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  let response: Response;
  try {
    response = await fetch(`${config.apiBaseUrl}/health`, { signal, cache: "no-store" });
  } catch {
    throw new ApiError("Unable to reach the API.");
  }
  if (response.status !== 200 && response.status !== 503) {
    throw new ApiError(`Unexpected response from the API (${response.status}).`, response.status);
  }
  return (await response.json()) as HealthResponse;
}

export async function listDocuments(signal?: AbortSignal): Promise<DocumentResponse[]> {
  let response: Response;
  try {
    response = await fetch(`${config.apiBaseUrl}/documents`, { signal, cache: "no-store" });
  } catch {
    throw new ApiError("Unable to reach the API.");
  }
  if (!response.ok) {
    throw new ApiError(await errorMessage(response, "Failed to load documents."), response.status);
  }
  return (await response.json()) as DocumentResponse[];
}

export async function deleteDocument(id: string): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${config.apiBaseUrl}/documents/${id}`, { method: "DELETE" });
  } catch {
    throw new ApiError("Unable to reach the API.");
  }
  if (!response.ok) {
    throw new ApiError(await errorMessage(response, "Failed to delete document."), response.status);
  }
}

/** Upload a file via XHR so we can report upload progress (fetch can't). */
export function uploadDocument(
  file: File,
  onProgress: (percent: number) => void,
): Promise<DocumentResponse> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${config.apiBaseUrl}/documents`);
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100));
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.responseText) as DocumentResponse);
        return;
      }
      let message = `Upload failed (${xhr.status}).`;
      try {
        message = (JSON.parse(xhr.responseText) as { error?: { message?: string } }).error?.message ?? message;
      } catch {
        // keep the status-code fallback
      }
      reject(new ApiError(message, xhr.status));
    };
    xhr.onerror = () => reject(new ApiError("Network error during upload."));
    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}

export interface ChatHandlers {
  onSources: (sources: Source[]) => void;
  onToken: (text: string) => void;
  onDone: (grounded: boolean, valid: number[], invalid: number[]) => void;
  onError: (message: string) => void;
}

/** Stream a grounded answer, dispatching parsed SSE events to the handlers. */
export async function streamChat(
  query: string,
  handlers: ChatHandlers,
  signal?: AbortSignal,
): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${config.apiBaseUrl}/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
      signal,
    });
  } catch {
    handlers.onError("Unable to reach the API.");
    return;
  }

  if (!response.ok || !response.body) {
    handlers.onError(await errorMessage(response, `Request failed (${response.status}).`));
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() ?? "";
    for (const block of blocks) {
      const line = block.split("\n").find((l) => l.startsWith("data: "));
      if (!line) continue;
      dispatch(JSON.parse(line.slice(6)) as ChatPayload, handlers);
    }
  }
}

function dispatch(payload: ChatPayload, handlers: ChatHandlers): void {
  switch (payload.type) {
    case "sources":
      handlers.onSources(payload.sources);
      break;
    case "token":
      handlers.onToken(payload.text);
      break;
    case "done":
      handlers.onDone(payload.grounded, payload.citations.valid, payload.citations.invalid);
      break;
    case "error":
      handlers.onError(payload.message);
      break;
  }
}

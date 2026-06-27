"use client";

import { useRef, useState } from "react";
import { AlertTriangle, CheckCircle2, Clock, Loader2, UploadCloud } from "lucide-react";

import { ApiError, uploadDocument } from "@/lib/api";
import { cn } from "@/lib/utils";

const ACCEPT = ".pdf,.txt,.md,.markdown";

type UploadStatus = "queued" | "uploading" | "done" | "error";

interface UploadItem {
  name: string;
  status: UploadStatus;
  percent: number;
  error?: string;
}

function StatusIcon({ status }: { status: UploadStatus }) {
  switch (status) {
    case "queued":
      return <Clock className="size-3.5 text-muted-foreground" />;
    case "uploading":
      return <Loader2 className="size-3.5 animate-spin text-primary" />;
    case "done":
      return <CheckCircle2 className="size-3.5 text-success" />;
    case "error":
      return <AlertTriangle className="size-3.5 text-danger" />;
  }
}

function statusText(item: UploadItem): string {
  switch (item.status) {
    case "queued":
      return "Queued";
    case "uploading":
      return `${item.percent}%`;
    case "done":
      return "Done";
    case "error":
      return "Failed";
  }
}

export function UploadDropzone({ onUploaded }: { onUploaded: () => void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [queue, setQueue] = useState<UploadItem[]>([]);

  const busy = queue.some((item) => item.status === "queued" || item.status === "uploading");

  function update(index: number, change: Partial<UploadItem>) {
    setQueue((prev) => prev.map((item, i) => (i === index ? { ...item, ...change } : item)));
  }

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    const list = Array.from(files);
    setQueue(list.map((file) => ({ name: file.name, status: "queued", percent: 0 })));

    // Sequential so progress is per-file and the document list refreshes as each lands.
    for (const [index, file] of list.entries()) {
      update(index, { status: "uploading", percent: 0 });
      try {
        await uploadDocument(file, (percent) => update(index, { percent }));
        update(index, { status: "done", percent: 100 });
        onUploaded();
      } catch (err) {
        update(index, {
          status: "error",
          error: err instanceof ApiError ? err.message : "Upload failed.",
        });
      }
    }
  }

  return (
    <div>
      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          void handleFiles(e.dataTransfer.files);
        }}
        disabled={busy}
        className={cn(
          "flex w-full flex-col items-center gap-2 rounded-xl border border-dashed border-border bg-card px-4 py-8 text-center transition-colors",
          dragging && "border-primary bg-muted",
          !busy && "hover:border-primary/60 hover:bg-muted",
        )}
      >
        <UploadCloud className="size-6 text-muted-foreground" />
        <span className="text-sm font-medium">
          {busy ? "Uploading…" : "Drop documents or click to upload"}
        </span>
        <span className="text-xs text-muted-foreground">PDF, TXT, or Markdown · multiple files</span>
      </button>

      <input
        ref={inputRef}
        type="file"
        accept={ACCEPT}
        multiple
        className="hidden"
        onChange={(e) => void handleFiles(e.target.files)}
      />

      {queue.length > 0 && (
        <ul className="mt-2 flex flex-col gap-1.5">
          {queue.map((item, i) => (
            <li key={`${item.name}-${i}`} className="rounded-lg border border-border bg-card px-2.5 py-1.5">
              <div className="flex items-center gap-2 text-xs">
                <StatusIcon status={item.status} />
                <span className="flex-1 truncate">{item.name}</span>
                <span className="text-muted-foreground">{statusText(item)}</span>
              </div>
              {item.status === "uploading" && (
                <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full bg-primary transition-[width]"
                    style={{ width: `${item.percent}%` }}
                  />
                </div>
              )}
              {item.status === "error" && item.error && (
                <p className="mt-1 text-xs text-danger">{item.error}</p>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

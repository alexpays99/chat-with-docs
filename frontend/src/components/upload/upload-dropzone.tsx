"use client";

import { useRef, useState } from "react";
import { AlertTriangle, UploadCloud } from "lucide-react";

import { ApiError, uploadDocument } from "@/lib/api";
import { cn } from "@/lib/utils";

const ACCEPT = ".pdf,.txt,.md,.markdown";

interface ActiveUpload {
  name: string;
  percent: number;
}

export function UploadDropzone({ onUploaded }: { onUploaded: () => void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [active, setActive] = useState<ActiveUpload | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setError(null);
    for (const file of Array.from(files)) {
      setActive({ name: file.name, percent: 0 });
      try {
        await uploadDocument(file, (percent) => setActive({ name: file.name, percent }));
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Upload failed.");
        setActive(null);
        return;
      }
    }
    setActive(null);
    onUploaded();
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
        disabled={active !== null}
        className={cn(
          "flex w-full flex-col items-center gap-2 rounded-xl border border-dashed border-border bg-card px-4 py-8 text-center transition-colors",
          dragging && "border-primary bg-muted",
          active === null && "hover:border-primary/60 hover:bg-muted",
        )}
      >
        <UploadCloud className="size-6 text-muted-foreground" />
        {active ? (
          <span className="text-sm text-muted-foreground">
            Uploading {active.name}… {active.percent}%
          </span>
        ) : (
          <>
            <span className="text-sm font-medium">Drop a document or click to upload</span>
            <span className="text-xs text-muted-foreground">PDF, TXT, or Markdown</span>
          </>
        )}
        {active && (
          <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-muted">
            <div
              className="h-full bg-primary transition-[width]"
              style={{ width: `${active.percent}%` }}
            />
          </div>
        )}
      </button>

      <input
        ref={inputRef}
        type="file"
        accept={ACCEPT}
        multiple
        className="hidden"
        onChange={(e) => void handleFiles(e.target.files)}
      />

      {error && (
        <p className="mt-2 flex items-start gap-1.5 text-xs text-danger">
          <AlertTriangle className="mt-0.5 size-3.5 shrink-0" />
          {error}
        </p>
      )}
    </div>
  );
}

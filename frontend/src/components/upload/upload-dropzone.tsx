"use client";

import { useRef, useState } from "react";
import { UploadCloud } from "lucide-react";

import { UploadQueue, UploadStatus, type UploadItem } from "@/components/upload/upload-queue";
import { uploadDocument } from "@/lib/api";
import { ApiError } from "@/lib/errors";
import { cn } from "@/lib/utils";

const ACCEPT = ".pdf,.txt,.md,.markdown";

export function UploadDropzone({ onUploaded }: { onUploaded: () => void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [queue, setQueue] = useState<UploadItem[]>([]);

  const busy = queue.some(
    (item) => item.status === UploadStatus.Queued || item.status === UploadStatus.Uploading,
  );

  function update(index: number, change: Partial<UploadItem>) {
    setQueue((prev) => prev.map((item, i) => (i === index ? { ...item, ...change } : item)));
  }

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    const list = Array.from(files);
    setQueue(list.map((file) => ({ name: file.name, status: UploadStatus.Queued, percent: 0 })));

    // Sequential so progress is per-file and the document list refreshes as each lands.
    for (const [index, file] of list.entries()) {
      update(index, { status: UploadStatus.Uploading, percent: 0 });
      try {
        await uploadDocument(file, (percent) => update(index, { percent }));
        update(index, { status: UploadStatus.Done, percent: 100 });
        onUploaded();
      } catch (err) {
        update(index, {
          status: UploadStatus.Error,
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

      <UploadQueue items={queue} />
    </div>
  );
}

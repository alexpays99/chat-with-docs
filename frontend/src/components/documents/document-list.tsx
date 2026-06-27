"use client";

import { useState } from "react";
import { AlertTriangle, FileText, Loader2, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { deleteDocument } from "@/lib/api";
import type { DocumentResponse, DocumentStatus } from "@/types/api";

const STATUS_VARIANT: Record<DocumentStatus, "success" | "muted" | "danger"> = {
  ready: "success",
  processing: "muted",
  failed: "danger",
};

interface RowProps {
  document: DocumentResponse;
  deleting: boolean;
  onDelete: (id: string) => void;
}

function DocumentRow({ document, deleting, onDelete }: RowProps) {
  return (
    <li className="flex items-center gap-2.5 rounded-lg border border-border bg-card px-3 py-2.5">
      <FileText className="size-4 shrink-0 text-muted-foreground" />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium">{document.filename}</p>
        <p className="text-xs text-muted-foreground">{document.chunk_count} chunks</p>
      </div>
      <Badge variant={STATUS_VARIANT[document.status]}>{document.status}</Badge>
      <button
        type="button"
        onClick={() => onDelete(document.id)}
        disabled={deleting}
        aria-label={`Delete ${document.filename}`}
        className="shrink-0 rounded p-1 text-muted-foreground hover:bg-muted hover:text-danger disabled:opacity-50"
      >
        {deleting ? <Loader2 className="size-4 animate-spin" /> : <Trash2 className="size-4" />}
      </button>
    </li>
  );
}

interface Props {
  documents: DocumentResponse[];
  state: "loading" | "error" | "ready";
  error: string | null;
  onChanged: () => void;
}

export function DocumentList({ documents, state, error, onChanged }: Props) {
  const [deleting, setDeleting] = useState<Set<string>>(new Set());

  async function handleDelete(id: string) {
    setDeleting((prev) => new Set(prev).add(id));
    try {
      await deleteDocument(id);
      onChanged();
    } finally {
      setDeleting((prev) => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
    }
  }

  if (state === "loading") {
    return (
      <div className="flex items-center gap-2 py-6 text-sm text-muted-foreground">
        <Loader2 className="size-4 animate-spin" /> Loading documents…
      </div>
    );
  }

  if (state === "error") {
    return (
      <div className="flex items-start gap-2 py-6 text-sm text-danger">
        <AlertTriangle className="mt-0.5 size-4 shrink-0" />
        <span>{error}</span>
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <p className="py-6 text-sm text-muted-foreground">
        No documents yet. Upload one above to start asking questions.
      </p>
    );
  }

  return (
    <ul className="flex flex-col gap-2">
      {documents.map((document) => (
        <DocumentRow
          key={document.id}
          document={document}
          deleting={deleting.has(document.id)}
          onDelete={handleDelete}
        />
      ))}
    </ul>
  );
}

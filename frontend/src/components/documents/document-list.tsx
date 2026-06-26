"use client";

import { AlertTriangle, FileText, Loader2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { DocumentResponse, DocumentStatus } from "@/types/api";

const STATUS_VARIANT: Record<DocumentStatus, "success" | "muted" | "danger"> = {
  ready: "success",
  processing: "muted",
  failed: "danger",
};

function DocumentRow({ document }: { document: DocumentResponse }) {
  return (
    <li className="flex items-center gap-3 rounded-lg border border-border bg-card px-3 py-2.5">
      <FileText className="size-4 shrink-0 text-muted-foreground" />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium">{document.filename}</p>
        <p className="text-xs text-muted-foreground">{document.chunk_count} chunks</p>
      </div>
      <Badge variant={STATUS_VARIANT[document.status]}>{document.status}</Badge>
    </li>
  );
}

interface Props {
  documents: DocumentResponse[];
  state: "loading" | "error" | "ready";
  error: string | null;
}

export function DocumentList({ documents, state, error }: Props) {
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
        <DocumentRow key={document.id} document={document} />
      ))}
    </ul>
  );
}

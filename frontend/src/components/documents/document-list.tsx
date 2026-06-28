"use client";

import { useState } from "react";
import { AlertTriangle, Loader2 } from "lucide-react";

import { DocumentListItem } from "@/components/documents/document-list-item";
import { LoadState } from "@/hooks/use-documents";
import { deleteDocument } from "@/lib/api";
import type { DocumentResponse } from "@/types/api";

interface DocumentListProps {
  documents: DocumentResponse[];
  state: LoadState;
  error: string | null;
  onChanged: () => void;
}

export function DocumentList({ documents, state, error, onChanged }: DocumentListProps) {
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

  if (state === LoadState.Loading) {
    return (
      <div className="flex items-center gap-2 py-6 text-sm text-muted-foreground">
        <Loader2 className="size-4 animate-spin" /> Loading documents…
      </div>
    );
  }

  if (state === LoadState.Error) {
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
        <DocumentListItem
          key={document.id}
          document={document}
          deleting={deleting.has(document.id)}
          onDelete={handleDelete}
        />
      ))}
    </ul>
  );
}

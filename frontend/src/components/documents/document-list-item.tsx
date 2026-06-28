import { FileText, Loader2, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { DocumentStatus, type DocumentResponse } from "@/types/api";

const STATUS_VARIANT: Record<DocumentStatus, "success" | "muted" | "danger"> = {
  [DocumentStatus.Ready]: "success",
  [DocumentStatus.Processing]: "muted",
  [DocumentStatus.Failed]: "danger",
};

interface DocumentListItemProps {
  document: DocumentResponse;
  deleting: boolean;
  onDelete: (id: string) => void;
}

export function DocumentListItem({ document, deleting, onDelete }: DocumentListItemProps) {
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

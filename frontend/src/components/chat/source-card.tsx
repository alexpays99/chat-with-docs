import { ChevronRight } from "lucide-react";

import { cn } from "@/lib/utils";
import type { Source } from "@/types/api";

interface SourceCardProps {
  source: Source;
  open: boolean;
  onToggle: (citation: number) => void;
  registerRef: (citation: number, el: HTMLDivElement | null) => void;
}

export function SourceCard({ source, open, onToggle, registerRef }: SourceCardProps) {
  const { filename, page, section } = source.source;
  const location = [page !== null ? `Page ${page}` : null, section].filter(Boolean).join(" · ");
  return (
    <div
      ref={(el) => registerRef(source.citation, el)}
      className={cn(
        "rounded-lg border bg-background px-3 py-2 transition-colors",
        open ? "border-primary/50" : "border-border",
      )}
    >
      <button
        type="button"
        onClick={() => onToggle(source.citation)}
        aria-expanded={open}
        aria-label={`Source ${source.citation}: ${filename}`}
        className="flex w-full items-start gap-2 text-left"
      >
        <span className="mt-0.5 inline-flex size-5 shrink-0 items-center justify-center rounded-md bg-primary/10 text-xs font-semibold text-primary">
          {source.citation}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-xs font-medium text-foreground">{filename}</span>
          {location && (
            <span className="block truncate text-xs text-muted-foreground">{location}</span>
          )}
        </span>
        <ChevronRight
          className={cn(
            "mt-0.5 size-3.5 shrink-0 text-muted-foreground transition-transform",
            open && "rotate-90",
          )}
        />
      </button>
      <p className={cn("mt-1.5 text-sm text-foreground", !open && "line-clamp-2")}>
        {source.content}
      </p>
    </div>
  );
}

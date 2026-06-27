"use client";

import { Fragment, useRef, useState } from "react";
import { AlertTriangle, CheckCircle2, ChevronRight, Info, ShieldQuestion } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/hooks/use-chat";
import type { Source } from "@/types/api";

const CITATION = /\[(\d+)\]/g;

function sourceLabel(source: Source): string {
  const ref = source.source;
  const parts = [ref.filename];
  if (ref.page !== null) parts.push(`p. ${ref.page}`);
  if (ref.section) parts.push(ref.section);
  return parts.join(" · ");
}

/** Render answer text, turning [n] markers into clickable pills (tooltip = source label). */
function renderWithCitations(
  content: string,
  onCite: (n: number) => void,
  labelFor: (n: number) => string | undefined,
) {
  const nodes: React.ReactNode[] = [];
  let last = 0;
  let match: RegExpExecArray | null;
  CITATION.lastIndex = 0;
  while ((match = CITATION.exec(content)) !== null) {
    if (match.index > last) {
      nodes.push(<Fragment key={last}>{content.slice(last, match.index)}</Fragment>);
    }
    const n = Number(match[1]);
    nodes.push(
      <button
        key={`c-${match.index}`}
        type="button"
        title={labelFor(n)}
        onClick={() => onCite(n)}
        className="mx-0.5 cursor-pointer rounded bg-primary/10 px-1 align-baseline text-xs font-semibold text-primary hover:bg-primary/20"
      >
        {n}
      </button>,
    );
    last = match.index + match[0].length;
  }
  if (last < content.length) nodes.push(<Fragment key={last}>{content.slice(last)}</Fragment>);
  return nodes;
}

function GroundingNote({ message }: { message: ChatMessage }) {
  if (message.status !== "done") return null;
  const invalid = message.invalidCitations ?? [];
  const count = message.validCitations?.length ?? message.sources.length;
  return (
    <div className="mt-2 flex flex-wrap items-center gap-2">
      {message.grounded ? (
        <Badge variant="success">
          <CheckCircle2 className="size-3.5" />
          Grounded in {count} source{count === 1 ? "" : "s"}
        </Badge>
      ) : (
        <Badge variant="muted">
          <ShieldQuestion className="size-3.5" />
          Not grounded in your documents
        </Badge>
      )}
      {invalid.length > 0 && (
        <span className="flex items-center gap-1 text-xs text-danger">
          <Info className="size-3.5" />
          {invalid.length} citation{invalid.length === 1 ? "" : "s"} could not be verified
        </span>
      )}
    </div>
  );
}

interface SourceCardProps {
  source: Source;
  open: boolean;
  onToggle: (citation: number) => void;
  registerRef: (citation: number, el: HTMLDivElement | null) => void;
}

function SourceCard({ source, open, onToggle, registerRef }: SourceCardProps) {
  const ref = source.source;
  const location = [ref.page !== null ? `Page ${ref.page}` : null, ref.section]
    .filter(Boolean)
    .join(" · ");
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
        className="flex w-full items-start gap-2 text-left"
      >
        <span className="mt-0.5 inline-flex size-5 shrink-0 items-center justify-center rounded-md bg-primary/10 text-[11px] font-semibold text-primary">
          {source.citation}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-xs font-medium text-foreground">{ref.filename}</span>
          {location && (
            <span className="block truncate text-[11px] text-muted-foreground">{location}</span>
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

export function Message({ message }: { message: ChatMessage }) {
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const refs = useRef<Map<number, HTMLDivElement | null>>(new Map());

  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[80%] rounded-2xl bg-primary px-4 py-2.5 text-primary-foreground">
          {message.content}
        </div>
      </div>
    );
  }

  const labelByCitation = new Map(message.sources.map((s) => [s.citation, sourceLabel(s)]));

  function toggle(citation: number) {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(citation)) next.delete(citation);
      else next.add(citation);
      return next;
    });
  }

  // Clicking [n] in the answer: expand that source and scroll it into view.
  function reveal(citation: number) {
    setExpanded((prev) => new Set(prev).add(citation));
    refs.current.get(citation)?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  const streamingPlaceholder = message.status === "streaming" && message.content === "";

  return (
    <div className="flex justify-start">
      <div className="max-w-[85%] rounded-2xl border border-border bg-card px-4 py-3">
        {streamingPlaceholder ? (
          <span className="animate-pulse text-sm text-muted-foreground">
            Reading your documents…
          </span>
        ) : (
          <p className="whitespace-pre-wrap text-sm text-foreground">
            {renderWithCitations(message.content, reveal, (n) => labelByCitation.get(n))}
          </p>
        )}

        {message.status === "error" && (
          <p className="mt-2 flex items-start gap-1.5 text-sm text-danger">
            <AlertTriangle className="mt-0.5 size-4 shrink-0" />
            {message.error}
          </p>
        )}

        <GroundingNote message={message} />

        {message.sources.length > 0 && (
          <div className="mt-3 flex flex-col gap-1.5 border-t border-border pt-3">
            <p className="text-xs font-medium text-muted-foreground">
              Sources ({message.sources.length})
            </p>
            {message.sources.map((source) => (
              <SourceCard
                key={source.chunk_id}
                source={source}
                open={expanded.has(source.citation)}
                onToggle={toggle}
                registerRef={(citation, el) => refs.current.set(citation, el)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

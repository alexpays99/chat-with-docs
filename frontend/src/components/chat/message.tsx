"use client";

import { Fragment, useState } from "react";
import { AlertTriangle, CheckCircle2, Info, ShieldQuestion } from "lucide-react";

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

/** Render answer text, turning [n] markers into buttons that reveal source n. */
function renderWithCitations(content: string, onCite: (n: number) => void) {
  const nodes: React.ReactNode[] = [];
  let last = 0;
  let match: RegExpExecArray | null;
  CITATION.lastIndex = 0;
  while ((match = CITATION.exec(content)) !== null) {
    if (match.index > last) nodes.push(<Fragment key={last}>{content.slice(last, match.index)}</Fragment>);
    const n = Number(match[1]);
    nodes.push(
      <button
        key={`c-${match.index}`}
        type="button"
        onClick={() => onCite(n)}
        className="mx-0.5 rounded bg-primary/10 px-1 text-xs font-medium text-primary hover:bg-primary/20"
      >
        [{n}]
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
  return (
    <div className="mt-2 flex flex-wrap items-center gap-2">
      {message.grounded ? (
        <Badge variant="success">
          <CheckCircle2 className="size-3.5" />
          Grounded in {message.validCitations?.length ?? message.sources.length} source
          {(message.validCitations?.length ?? message.sources.length) === 1 ? "" : "s"}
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

function SourcePanel({ sources, highlighted }: { sources: Source[]; highlighted: number | null }) {
  if (sources.length === 0) return null;
  return (
    <div className="mt-3 flex flex-col gap-2 border-t border-border pt-3">
      <p className="text-xs font-medium text-muted-foreground">Sources</p>
      {sources.map((source) => (
        <div
          key={source.chunk_id}
          className={cn(
            "rounded-lg border border-border bg-background px-3 py-2 transition-colors",
            highlighted === source.citation && "border-primary bg-primary/5",
          )}
        >
          <p className="mb-1 text-xs font-medium text-muted-foreground">
            [{source.citation}] {sourceLabel(source)}
          </p>
          <p className="text-sm text-foreground">{source.content}</p>
        </div>
      ))}
    </div>
  );
}

export function Message({ message }: { message: ChatMessage }) {
  const [highlighted, setHighlighted] = useState<number | null>(null);

  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[80%] rounded-2xl bg-primary px-4 py-2.5 text-primary-foreground">
          {message.content}
        </div>
      </div>
    );
  }

  const streamingPlaceholder = message.status === "streaming" && message.content === "";

  return (
    <div className="flex justify-start">
      <div className="max-w-[85%] rounded-2xl border border-border bg-card px-4 py-3">
        {streamingPlaceholder ? (
          <span className="animate-pulse text-sm text-muted-foreground">Reading your documents…</span>
        ) : (
          <p className="whitespace-pre-wrap text-sm text-foreground">
            {renderWithCitations(message.content, setHighlighted)}
          </p>
        )}

        {message.status === "error" && (
          <p className="mt-2 flex items-start gap-1.5 text-sm text-danger">
            <AlertTriangle className="mt-0.5 size-4 shrink-0" />
            {message.error}
          </p>
        )}

        <GroundingNote message={message} />
        <SourcePanel sources={message.sources} highlighted={highlighted} />
      </div>
    </div>
  );
}

"use client";

import { useRef, useState } from "react";
import { AlertTriangle } from "lucide-react";

import { CitedText } from "@/components/chat/cited-text";
import { GroundingNote } from "@/components/chat/grounding-note";
import { SourceList } from "@/components/chat/source-list";
import type { Source } from "@/types/api";
import type { ChatMessage } from "@/types/chat";

function sourceLabel(source: Source): string {
  const { filename, page, section } = source.source;
  const parts = [filename];
  if (page !== null) parts.push(`p. ${page}`);
  if (section) parts.push(section);
  return parts.join(" · ");
}

export function AssistantMessage({ message }: { message: ChatMessage }) {
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const refs = useRef<Map<number, HTMLDivElement | null>>(new Map());

  const labels = new Map(message.sources.map((s) => [s.citation, sourceLabel(s)]));

  // Once answered, show only the sources the answer actually cited, so the "Grounded in N
  // sources" count, the cards below, and the inline [n] markers all agree. While streaming
  // (no citations yet) show every retrieved passage as a live preview.
  const cited = new Set(message.validCitations ?? []);
  const sources =
    message.status === "done" && message.validCitations !== undefined
      ? message.sources.filter((s) => cited.has(s.citation))
      : message.sources;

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
          <CitedText content={message.content} onCite={reveal} labelFor={(n) => labels.get(n)} />
        )}

        {message.status === "error" && (
          <p className="mt-2 flex items-start gap-1.5 text-sm text-danger">
            <AlertTriangle className="mt-0.5 size-4 shrink-0" />
            {message.error}
          </p>
        )}

        <GroundingNote message={message} />
        <SourceList
          sources={sources}
          expanded={expanded}
          onToggle={toggle}
          registerRef={(citation, el) => refs.current.set(citation, el)}
        />
      </div>
    </div>
  );
}

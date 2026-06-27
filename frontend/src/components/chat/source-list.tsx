import { SourceCard } from "@/components/chat/source-card";
import type { Source } from "@/types/api";

interface SourceListProps {
  sources: Source[];
  expanded: Set<number>;
  onToggle: (citation: number) => void;
  registerRef: (citation: number, el: HTMLDivElement | null) => void;
}

export function SourceList({ sources, expanded, onToggle, registerRef }: SourceListProps) {
  if (sources.length === 0) return null;
  return (
    <div className="mt-3 flex flex-col gap-1.5 border-t border-border pt-3">
      <p className="text-xs font-medium text-muted-foreground">Sources ({sources.length})</p>
      {sources.map((source) => (
        <SourceCard
          key={source.chunk_id}
          source={source}
          open={expanded.has(source.citation)}
          onToggle={onToggle}
          registerRef={registerRef}
        />
      ))}
    </div>
  );
}

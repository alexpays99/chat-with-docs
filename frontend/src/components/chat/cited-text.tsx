import { Fragment } from "react";

const CITATION = /\[(\d+)\]/g;

interface CitedTextProps {
  content: string;
  onCite: (n: number) => void;
  labelFor: (n: number) => string | undefined;
}

/** Answer text with inline [n] markers turned into clickable pills (tooltip = source label). */
export function CitedText({ content, onCite, labelFor }: CitedTextProps) {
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
  return <p className="whitespace-pre-wrap text-sm text-foreground">{nodes}</p>;
}

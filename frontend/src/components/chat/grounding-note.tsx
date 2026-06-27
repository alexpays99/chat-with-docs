import { CheckCircle2, Info, ShieldQuestion } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { ChatMessage } from "@/types/chat";

/** Trust line under the answer: how many sources it cites, plus any unverifiable citations. */
export function GroundingNote({ message }: { message: ChatMessage }) {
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

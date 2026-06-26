"use client";

import { useCallback, useState } from "react";

import { streamChat } from "@/lib/api";
import type { Source } from "@/types/api";

export type MessageStatus = "streaming" | "done" | "error";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources: Source[];
  status: MessageStatus;
  grounded?: boolean;
  validCitations?: number[];
  invalidCitations?: number[];
  error?: string;
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);

  const patch = useCallback((id: string, change: Partial<ChatMessage>) => {
    setMessages((prev) => prev.map((m) => (m.id === id ? { ...m, ...change } : m)));
  }, []);

  const send = useCallback(
    async (query: string) => {
      const assistantId = crypto.randomUUID();
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "user", content: query, sources: [], status: "done" },
        { id: assistantId, role: "assistant", content: "", sources: [], status: "streaming" },
      ]);
      setIsStreaming(true);

      await streamChat(query, {
        onSources: (sources) => patch(assistantId, { sources }),
        onToken: (text) =>
          setMessages((prev) =>
            prev.map((m) => (m.id === assistantId ? { ...m, content: m.content + text } : m)),
          ),
        onDone: (grounded, valid, invalid) =>
          patch(assistantId, {
            status: "done",
            grounded,
            validCitations: valid,
            invalidCitations: invalid,
          }),
        onError: (message) => patch(assistantId, { status: "error", error: message }),
      });

      setIsStreaming(false);
    },
    [patch],
  );

  return { messages, isStreaming, send };
}

"use client";

import { useCallback, useEffect, useState } from "react";

import { streamChat } from "@/lib/api";
import { MessageStatus, type ChatMessage } from "@/types/chat";

const STORAGE_KEY = "chat-with-docs:messages";

function loadStored(): ChatMessage[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const stored = JSON.parse(raw) as ChatMessage[];
    // A reload kills any in-flight stream; settle interrupted messages.
    return stored.map((m) =>
      m.status === MessageStatus.Streaming ? { ...m, status: MessageStatus.Done } : m,
    );
  } catch {
    return [];
  }
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [hydrated, setHydrated] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);

  // Load persisted history once on mount (client only), then persist on change.
  useEffect(() => {
    setMessages(loadStored());
    setHydrated(true);
  }, []);
  useEffect(() => {
    if (!hydrated) return;
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
    } catch {
      // storage full / unavailable — non-fatal
    }
  }, [messages, hydrated]);

  const patch = useCallback((id: string, change: Partial<ChatMessage>) => {
    setMessages((prev) => prev.map((m) => (m.id === id ? { ...m, ...change } : m)));
  }, []);

  const send = useCallback(
    async (query: string) => {
      const assistantId = crypto.randomUUID();
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "user",
          content: query,
          sources: [],
          status: MessageStatus.Done,
        },
        {
          id: assistantId,
          role: "assistant",
          content: "",
          sources: [],
          status: MessageStatus.Streaming,
        },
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
            status: MessageStatus.Done,
            grounded,
            validCitations: valid,
            invalidCitations: invalid,
          }),
        onError: (message) => patch(assistantId, { status: MessageStatus.Error, error: message }),
      });

      setIsStreaming(false);
    },
    [patch],
  );

  const clear = useCallback(() => setMessages([]), []);

  return { messages, isStreaming, send, clear };
}

"use client";

import { useEffect, useRef, useState } from "react";
import { Eraser, MessageSquareText, SendHorizonal } from "lucide-react";

import { Message } from "@/components/chat/message";
import { Button } from "@/components/ui/button";
import { useChat } from "@/hooks/use-chat";

export function ChatPanel({ hasDocuments }: { hasDocuments: boolean }) {
  const { messages, isStreaming, send, clear } = useChat();
  const [query, setQuery] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  function submit() {
    const trimmed = query.trim();
    if (!trimmed || isStreaming) return;
    setQuery("");
    void send(trimmed);
  }

  return (
    <div className="flex h-full flex-col">
      {messages.length > 0 && (
        <div className="flex items-center justify-end border-b border-border px-4 py-2">
          <button
            type="button"
            onClick={clear}
            disabled={isStreaming}
            className="flex items-center gap-1.5 rounded-md px-2 py-1 text-xs text-muted-foreground hover:bg-muted hover:text-foreground disabled:opacity-50"
          >
            <Eraser className="size-3.5" />
            Clear chat
          </button>
        </div>
      )}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-2 text-center text-muted-foreground">
            <MessageSquareText className="size-8" />
            <p className="text-sm">
              {hasDocuments
                ? "Ask a question about your documents. Answers are grounded in your sources, with citations."
                : "Upload a document to start. Answers will be grounded only in what you provide."}
            </p>
          </div>
        ) : (
          <div className="mx-auto flex max-w-3xl flex-col gap-4">
            {messages.map((message) => (
              <Message key={message.id} message={message} />
            ))}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      <div className="border-t border-border bg-background px-4 py-3">
        <div className="mx-auto flex max-w-3xl items-end gap-2">
          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submit();
              }
            }}
            rows={1}
            disabled={!hasDocuments}
            aria-label="Ask a question about your documents"
            placeholder={
              hasDocuments ? "Ask a question about your documents…" : "Upload a document first…"
            }
            className="max-h-32 flex-1 resize-none rounded-lg border border-border bg-card px-3 py-2.5 text-sm outline-none focus:border-primary/60 disabled:opacity-60"
          />
          <Button
            size="icon"
            onClick={submit}
            disabled={!hasDocuments || isStreaming || query.trim() === ""}
            aria-label="Send"
          >
            <SendHorizonal className="size-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}

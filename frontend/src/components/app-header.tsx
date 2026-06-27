"use client";

import { useEffect, useState } from "react";

import { getHealth } from "@/lib/api";
import { cn } from "@/lib/utils";

type Status = "ok" | "degraded" | "down";

const LABEL: Record<Status, string> = {
  ok: "All systems healthy",
  degraded: "Degraded",
  down: "API unreachable",
};

const DOT: Record<Status, string> = {
  ok: "bg-success",
  degraded: "bg-danger",
  down: "bg-danger",
};

export function AppHeader() {
  const [status, setStatus] = useState<Status | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal)
      .then((health) => setStatus(health.status === "healthy" ? "ok" : "degraded"))
      .catch(() => {
        if (!controller.signal.aborted) setStatus("down");
      });
    return () => controller.abort();
  }, []);

  return (
    <header className="flex items-center justify-between border-b border-border bg-card px-6 py-3">
      <div>
        <h1 className="text-base font-semibold tracking-tight">Chat With Your Docs</h1>
        <p className="text-xs text-muted-foreground">Grounded answers with verifiable citations</p>
      </div>
      {status && (
        <div role="status" className="flex items-center gap-2 text-xs text-muted-foreground">
          <span aria-hidden className={cn("size-2 rounded-full", DOT[status])} />
          {LABEL[status]}
        </div>
      )}
    </header>
  );
}

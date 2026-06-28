"use client";

import { useEffect, useState } from "react";

import { getHealth } from "@/lib/api";
import { cn } from "@/lib/utils";
import { ServiceStatus } from "@/types/health";

enum Status {
  Ok = "ok",
  Degraded = "degraded",
  Down = "down",
}

const LABEL: Record<Status, string> = {
  [Status.Ok]: "All systems healthy",
  [Status.Degraded]: "Degraded",
  [Status.Down]: "API unreachable",
};

const DOT: Record<Status, string> = {
  [Status.Ok]: "bg-success",
  [Status.Degraded]: "bg-danger",
  [Status.Down]: "bg-danger",
};

export function AppHeader() {
  const [status, setStatus] = useState<Status | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal)
      .then((health) =>
        setStatus(health.status === ServiceStatus.Healthy ? Status.Ok : Status.Degraded),
      )
      .catch(() => {
        if (!controller.signal.aborted) setStatus(Status.Down);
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

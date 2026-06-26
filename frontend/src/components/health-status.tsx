"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, XCircle } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError, getHealth } from "@/lib/api";
import type { DependencyStatus, HealthResponse } from "@/types/health";

// Explicit, exhaustive UI state — no ambiguous "is it loading or errored?" booleans.
type LoadState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; data: HealthResponse };

function DependencyBadge({ label, status }: { label: string; status: DependencyStatus }) {
  const ok = status === "ok";
  return (
    <div className="flex items-center justify-between py-1.5">
      <span className="text-sm text-foreground">{label}</span>
      <Badge variant={ok ? "success" : "danger"}>
        {ok ? <CheckCircle2 className="size-3.5" /> : <XCircle className="size-3.5" />}
        {ok ? "ok" : "error"}
      </Badge>
    </div>
  );
}

/** Confirms the web -> api -> db path from the browser, with loading/error/ready states. */
export function HealthStatus() {
  const [state, setState] = useState<LoadState>({ kind: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal)
      .then((data) => setState({ kind: "ready", data }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const message = error instanceof ApiError ? error.message : "Something went wrong.";
        setState({ kind: "error", message });
      });
    return () => controller.abort();
  }, []);

  return (
    <Card className="w-full max-w-md">
      <CardHeader>
        <CardTitle>System status</CardTitle>
        <CardDescription>Live connectivity across the application.</CardDescription>
      </CardHeader>
      <CardContent>
        {state.kind === "loading" && (
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin" />
            Checking services…
          </div>
        )}

        {state.kind === "error" && (
          <div className="flex items-start gap-2 text-sm text-danger">
            <AlertTriangle className="mt-0.5 size-4 shrink-0" />
            <span>{state.message}</span>
          </div>
        )}

        {state.kind === "ready" && (
          <div className="divide-y divide-border">
            <DependencyBadge label="API" status="ok" />
            <DependencyBadge label="Database" status={state.data.database} />
            <DependencyBadge label="pgvector" status={state.data.pgvector} />
          </div>
        )}
      </CardContent>
    </Card>
  );
}

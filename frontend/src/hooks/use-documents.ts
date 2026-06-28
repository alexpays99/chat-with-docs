"use client";

import { useCallback, useEffect, useState } from "react";

import { listDocuments } from "@/lib/api";
import { ApiError } from "@/lib/errors";
import type { DocumentResponse } from "@/types/api";

export enum LoadState {
  Loading = "loading",
  Error = "error",
  Ready = "ready",
}

export function useDocuments() {
  const [documents, setDocuments] = useState<DocumentResponse[]>([]);
  const [state, setState] = useState<LoadState>(LoadState.Loading);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      setDocuments(await listDocuments());
      setState(LoadState.Ready);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
      setState(LoadState.Error);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { documents, state, error, refresh };
}

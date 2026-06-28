import { AlertTriangle, CheckCircle2, Clock, Loader2 } from "lucide-react";

export enum UploadStatus {
  Queued = "queued",
  Uploading = "uploading",
  Done = "done",
  Error = "error",
}

export interface UploadItem {
  name: string;
  status: UploadStatus;
  percent: number;
  error?: string;
}

function StatusIcon({ status }: { status: UploadStatus }) {
  switch (status) {
    case UploadStatus.Queued:
      return <Clock className="size-3.5 text-muted-foreground" />;
    case UploadStatus.Uploading:
      return <Loader2 className="size-3.5 animate-spin text-primary" />;
    case UploadStatus.Done:
      return <CheckCircle2 className="size-3.5 text-success" />;
    case UploadStatus.Error:
      return <AlertTriangle className="size-3.5 text-danger" />;
  }
}

function statusText(item: UploadItem): string {
  switch (item.status) {
    case UploadStatus.Queued:
      return "Queued";
    case UploadStatus.Uploading:
      return `${item.percent}%`;
    case UploadStatus.Done:
      return "Done";
    case UploadStatus.Error:
      return "Failed";
  }
}

export function UploadQueue({ items }: { items: UploadItem[] }) {
  if (items.length === 0) return null;
  return (
    <ul className="mt-2 flex flex-col gap-1.5">
      {items.map((item, i) => (
        <li
          key={`${item.name}-${i}`}
          className="rounded-lg border border-border bg-card px-2.5 py-1.5"
        >
          <div className="flex items-center gap-2 text-xs">
            <StatusIcon status={item.status} />
            <span className="flex-1 truncate">{item.name}</span>
            <span className="text-muted-foreground">{statusText(item)}</span>
          </div>
          {item.status === UploadStatus.Uploading && (
            <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-muted">
              <div
                className="h-full bg-primary transition-[width]"
                style={{ width: `${item.percent}%` }}
              />
            </div>
          )}
          {item.status === UploadStatus.Error && item.error && (
            <p className="mt-1 text-xs text-danger">{item.error}</p>
          )}
        </li>
      ))}
    </ul>
  );
}

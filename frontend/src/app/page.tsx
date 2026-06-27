"use client";

import { AppHeader } from "@/components/app-header";
import { ChatPanel } from "@/components/chat/chat-panel";
import { DocumentList } from "@/components/documents/document-list";
import { UploadDropzone } from "@/components/upload/upload-dropzone";
import { useDocuments } from "@/hooks/use-documents";

export default function Home() {
  const { documents, state, error, refresh } = useDocuments();

  return (
    <div className="flex h-screen flex-col">
      <AppHeader />
      <div className="grid flex-1 grid-cols-[20rem_1fr] overflow-hidden">
        <aside className="flex flex-col gap-4 overflow-y-auto border-r border-border bg-card p-4">
          <UploadDropzone onUploaded={refresh} />
          <DocumentList documents={documents} state={state} error={error} onChanged={refresh} />
        </aside>
        <main className="overflow-hidden bg-background">
          <ChatPanel hasDocuments={documents.length > 0} />
        </main>
      </div>
    </div>
  );
}

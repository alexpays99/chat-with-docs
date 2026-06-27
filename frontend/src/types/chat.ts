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

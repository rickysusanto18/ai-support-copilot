
import { apiRequest } from "./client";

export interface ConversationSummary {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface SavedMessage {
  id: number;
  conversation_id: number;
  role: "user" | "assistant";
  content: string;
  citations: {
    chunk_id?: number;
    document_id?: number;
    content?: string;
    similarity?: number;
  }[];
  confidence: number | null;
  request_id: string | null;
  created_at: string;
}

export interface ConversationDetail extends ConversationSummary {
  messages: SavedMessage[];
}

export async function fetchConversations(): Promise<ConversationSummary[]> {
  const result = await apiRequest<{
    conversations: ConversationSummary[];
  }>("/api/v1/conversations");

  return result.conversations;
}

export async function fetchConversation(
  id: number,
): Promise<ConversationDetail> {
  return apiRequest<ConversationDetail>(`/api/v1/conversations/${id}`);
}

export async function deleteConversation(id: number): Promise<void> {
  await apiRequest<void>(`/api/v1/conversations/${id}`, {
    method: "DELETE",
  });
}

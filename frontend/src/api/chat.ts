
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

export interface ChatRequest {
  message: string;
  conversation_id?: number;
}

export interface Citation {
  chunk_id?: number;
  document_id?: number;
  content?: string;
  similarity?: number;
}

export interface ChatResponse {
  answer: string;
  confidence: number;
  citations: Citation[];
  tools_used: string[];
  conversation_id?: number;
}

export class ApiError extends Error {
  public readonly status: number;
  public readonly requestID?: string;

  constructor(message: string, status: number, requestID?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.requestID = requestID;
  }
}

export interface StreamingComplete {
  answer: string;
  confidence: number;
  citations: Citation[];
  tools_used: string[];
  retrieved_chunk_ids?: number[];
  conversation_id?: number;
  request_id?: string;
}

interface StreamCallbacks {
  onToken: (fragment: string) => void;
}

// Normal Non SSE chat request
export async function sendChat(
  message: string,
  conversationID?: number,
): Promise<{ data: ChatResponse; requestID?: string }> {
  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}/api/v1/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message,
        ...(conversationID !== undefined
          ? { conversation_id: conversationID }
          : {}),
      } satisfies ChatRequest),
    });
  } catch {
    throw new ApiError("Cannot reach BE server", 0);
  }

  const requestID =
    response.headers.get("X-Request-ID") ?? undefined;

  if (!response.ok) {
    let detail = `Request failed, status: ${response.status}`;

    try {
      const body: { detail?: string } = await response.json();

      if (typeof body.detail === "string") {
        detail = body.detail;
      }
    } catch {
      // Keep the default error message
    }

    throw new ApiError(detail, response.status, requestID);
  }

  let data: ChatResponse;

  try {
    data = (await response.json()) as ChatResponse;
  } catch {
    throw new ApiError(
      "Server returned invalid response",
      response.status,
      requestID,
    );
  }

  return { data, requestID };
}

// Streaming SSE chat request
export async function sendChatStream(
  message: string,
  conversationID: number | undefined,
  callbacks: StreamCallbacks,
): Promise<{ data: ChatResponse; requestID?: string }> {
  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}/api/v1/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
      body: JSON.stringify({
        message,
        ...(conversationID !== undefined
          ? { conversation_id: conversationID }
          : {}),
      } satisfies ChatRequest),
    });
  } catch {
    throw new ApiError("Cannot reach BE server", 0);
  }

  const requestID =
    response.headers.get("X-Request-ID") ?? undefined;

  if (!response.ok) {
    let detail = `Request failed, status: ${response.status}`;

    try {
      const body: { detail?: string } = await response.json();

      if (typeof body.detail === "string") {
        detail = body.detail;
      }
    } catch {
      // Keep the default error message.
    }

    throw new ApiError(detail, response.status, requestID);
  }

  if (!response.body) {
    throw new ApiError(
      "Server did not provide a streaming response",
      response.status,
      requestID,
    );
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";

  // IMPORTANT:
  // Use an object to hold the completion result.
  // This avoids TypeScript incorrectly narrowing the
  // variable to null after assignments inside processEvent().
  const completion: {
    value: StreamingComplete | null;
  } = {
    value: null,
  };

  function processEvent(block: string): void {
    let event = "message";
    const dataLines: string[] = [];

    for (const line of block.split(/\r?\n/)) {
      if (line.startsWith("event:")) {
        event = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trimStart());
      }
    }

    if (dataLines.length === 0) {
      return;
    }

    const rawData = dataLines.join("\n");

    let data: Record<string, unknown>;

    try {
      data = JSON.parse(rawData) as Record<string, unknown>;
    } catch {
      throw new ApiError(
        "Server returned invalid streaming data",
        response.status,
        requestID,
      );
    }

    if (event === "token") {
      if (typeof data.text === "string") {
        callbacks.onToken(data.text);
      }
    } else if (event === "complete") {
      if (
        typeof data.answer !== "string" ||
        typeof data.confidence !== "number"
      ) {
        throw new ApiError(
          "Invalid streaming completion response",
          response.status,
          requestID,
        );
      }

      completion.value = {
        answer: data.answer,
        confidence: data.confidence,
        citations: Array.isArray(data.citations)
          ? (data.citations as Citation[])
          : [],
        tools_used: Array.isArray(data.tools_used)
          ? (data.tools_used as string[])
          : [],
        retrieved_chunk_ids: Array.isArray(data.retrieved_chunk_ids)
          ? (data.retrieved_chunk_ids as number[])
          : undefined,
        conversation_id:
          typeof data.conversation_id === "number"
            ? data.conversation_id
            : undefined,
        request_id:
          typeof data.request_id === "string"
            ? data.request_id
            : undefined,
      };
    } else if (event === "fallback") {
      if (typeof data.answer !== "string") {
        throw new ApiError(
          "Invalid fallback response",
          response.status,
          requestID,
        );
      }

      callbacks.onToken(data.answer);

      completion.value = {
        answer: data.answer,
        confidence: 0,
        citations: [],
        tools_used: [],
        conversation_id:
          typeof data.conversation_id === "number"
            ? data.conversation_id
            : undefined,
        request_id:
          typeof data.request_id === "string"
            ? data.request_id
            : undefined,
      };
    } else if (event === "error") {
      throw new ApiError(
        typeof data.message === "string"
          ? data.message
          : "Streaming request failed",
        response.status,
        typeof data.request_id === "string"
          ? data.request_id
          : requestID,
      );
    }
  }

  try {
    while (true) {
      const { done, value } = await reader.read();

      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });

      const blocks = buffer.split(/\r?\n\r?\n/);

      buffer = blocks.pop() ?? "";

      for (const block of blocks) {
        processEvent(block);
      }
    }

    // Flush the decoder and process the final incomplete block
    buffer += decoder.decode();

    if (buffer.trim()) {
      processEvent(buffer);
    }
  } catch (error) {
    await reader.cancel().catch(() => undefined);

    if (error instanceof ApiError) {
      throw error;
    }

    throw new ApiError(
      "The streaming connection was interrupted.",
      response.status,
      requestID,
    );
  } finally {
    reader.releaseLock();
  }

  // Check whether the backend actually sent a completion event
  const completedData = completion.value;

  if (!completedData) {
    throw new ApiError(
      "The streaming response ended without a completion event.",
      response.status,
      requestID,
    );
  }

  // Return the final response in the same format as sendChat()
  return {
    data: {
      answer: completedData.answer,
      confidence: completedData.confidence,
      citations: completedData.citations,
      tools_used: completedData.tools_used,
      conversation_id: completedData.conversation_id,
    },
    requestID: completedData.request_id ?? requestID,
  };
}

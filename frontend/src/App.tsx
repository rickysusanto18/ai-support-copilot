
import { useEffect, useState } from "react";
/*import { ApiError, sendChat } from "./api/chat";*/
import { ApiError, sendChatStream } from "./api/chat";
import ChatMessage, { type ChatMessageData} from "./components/ChatMessage";
import { fetchConversations, fetchConversation, deleteConversation, type ConversationSummary} from "./api/conversations";
import "./App.css";

function App() {
  const [messages, setMessages] = useState<ChatMessageData[]>([]);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [lastQuestion, setLastQuestion] = useState("");
  const [conversationID, setConversationID] = useState<number | undefined>(undefined);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);

  function startNewConversation() {
    setConversationID(undefined);
    setMessages([]);
    setMessage("");
    setError("");
    setLastQuestion("");
  }

  async function selectConversation(id: number) {
    if (loading) return;

    try {
      setHistoryError(null);

      const conversation = await fetchConversation(id);

      setConversationID(conversation.id);

      setMessages(
        conversation.messages.map((message) => ({
          id: String(message.id),
          role: message.role,
          content: message.content,
          citations: message.citations,
          requestId: message.request_id ?? undefined,
        })),
      );

      setError("");
      setLastQuestion("");
      setMessage("");
    } catch (error) {
      setHistoryError(
        error instanceof Error
          ? error.message
          : "Unable to load this conversation",
      );
    }
  }

  useEffect(() => { 
    async function loadHistory() {
      try {
        setHistoryError(null);

        const result = await fetchConversations();
        setConversations(result);
      } catch (error) {
        setHistoryError(
          error instanceof Error
            ? error.message
            : "Unable to load conversation history.",
        );
      } finally {
        setHistoryLoading(false);
      }
    }

    void loadHistory();
  }, []);

  
  async function submitQuestion(question: string) {
    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || loading) return;

    setMessage("");
    setError("");
    setLastQuestion(trimmedQuestion);
    setLoading(true);

    const assistantMessageId = crypto.randomUUID();

    setMessages((current) => [
      ...current,
      {
        id: crypto.randomUUID(),
        role: "user",
        content: trimmedQuestion,
      },
      {
        id: assistantMessageId,
        role: "assistant",
        content: "",
        citations: [],
      },
    ]);

    try {
      const result = await sendChatStream(
        trimmedQuestion,
        conversationID,
        {
          onToken: (fragment) => {
            setMessages((current) =>
              current.map((item) =>
                item.id === assistantMessageId
                  ? {
                      ...item,
                      content: item.content + fragment,
                    }
                  : item,
              ),
            );
          },
        },
      );

      setLoading(false);

      if (result.data.conversation_id !== undefined) {
        setConversationID(result.data.conversation_id);
      }

      setMessages((current) =>
        current.map((item) =>
          item.id === assistantMessageId
            ? {
                ...item,
                content: result.data.answer,
                citations: result.data.citations,
                requestId: result.requestID,
              }
            : item,
        ),
      );

      try {
        const updatedConversations = await fetchConversations();
        setConversations(updatedConversations);
      } catch (historyError) {
        console.error(
          "Cannot refresh conversation history:",
          historyError,
        );
      }
    } catch (err) {
      setMessages((current) =>
        current.filter((item) => item.id !== assistantMessageId),
      );

      if (err instanceof ApiError) {
        setError(
          `${err.message}${
            err.requestID ? ` Request ID: ${err.requestID}` : ""
          }`,
        );
      } else {
        setError("Something went wrong. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submitQuestion(message);
  }

  
return (
  <main className="app-shell">
    {/* Header */}
    <header className="app-header">
      <div className="brand-mark" aria-hidden="true">
        AI
      </div>

      <div>
        <p>AI-powered customer support</p>
      </div>

      <span className="status-indicator">Assistant</span>
    </header>

    {/* Main workspace: sidebar + chat */}
    <div className="chat-workspace">

      {/* Conversation sidebar */}
      <aside className="conversation-sidebar">
        <button
          type="button"
          className="new-conversation-button"
          disabled={loading}
          onClick={startNewConversation}
        >
          + New conversation
        </button>

        <h2>Recent conversations</h2>

        {historyLoading && <p>Loading conversations...</p>}

        {historyError && (
          <p className="history-error">{historyError}</p>
        )}

        {!historyLoading && conversations.length === 0 && (
          <p className="empty-history">No conversations yet.</p>
        )}

        <div className="conversation-list">
          {conversations.map((conversation) => (
            <div
              key={conversation.id}
              className={`conversation-item ${
                conversationID === conversation.id ? "active" : ""
              }`}
            >
              <button
                type="button"
                className="conversation-select"
                disabled={loading}
                onClick={() => void selectConversation(conversation.id)}
              >
                {conversation.title}
              </button>

              <button
                type="button"
                className="conversation-delete"
                aria-label={`Delete ${conversation.title}`}
                onClick={async () => {
                  try {
                    await deleteConversation(conversation.id);

                    setConversations((current) =>
                      current.filter(
                        (item) => item.id !== conversation.id,
                      ),
                    );

                    if (conversationID === conversation.id) {
                      startNewConversation();
                    }
                  } catch (error) {
                    setHistoryError(
                      error instanceof Error
                        ? error.message
                        : "Unable to delete conversation",
                    );
                  }
                }}
              >
                ×
              </button>
            </div>
          ))}
        </div>
      </aside>

      {/* Chat area */}
      <div className="chat-main">

        <section
          className="chat-panel"
          aria-label="Chat conversation"
        >
          {messages.length === 0 && (
            <div className="welcome-panel">
              <div className="welcome-icon" aria-hidden="true">
                ✦
              </div>

              <h2>How can I help you today?</h2>

              <p>
                Ask a question about your support documentation.
                I'll look for relevant information before answering.
              </p>

              <div className="suggestion-list">
                {[
                  "How do I reset my password?",
                  "What is the refund policy?",
                ].map((suggestion) => (
                  <button
                    className="suggestion-button"
                    key={suggestion}
                    type="button"
                    disabled={loading}
                    onClick={() => void submitQuestion(suggestion)}
                  >
                    {suggestion}
                    <span aria-hidden="true">→</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((item) => (
            <ChatMessage key={item.id} message={item} />
          ))}

          {loading && (
            <div
              className="loading-message"
              role="status"
              aria-live="polite"
            >
              <span className="loading-dot" />
              <span className="loading-dot" />
              <span className="loading-dot" />
              <span>Assistant is responding…</span>
            </div>
          )}

          {error && (
            <div className="error-panel" role="alert">
              <p>{error}</p>

              <button
                type="button"
                disabled={loading}
                onClick={() => void submitQuestion(lastQuestion)}
              >
                Retry request
              </button>
            </div>
          )}
        </section>

        {/* Message composer */}
        <form className="composer" onSubmit={handleSubmit}>
          <label className="sr-only" htmlFor="chat-message">
            Your question
          </label>

          <textarea
            id="chat-message"
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                void submitQuestion(message);
              }
            }}
            placeholder="Ask a support question..."
            maxLength={4000}
            rows={2}
            disabled={loading}
          />

          <button
            className="send-button"
            type="submit"
            disabled={loading || !message.trim()}
          >
            {loading ? "Sending…" : "Send"}
          </button>

          <p className="composer-hint">
            &copy; {new Date().getFullYear()} AI Support Copilot.
            All Rights Reserved
          </p>
        </form>

      </div>
    </div>
  </main>
);

}

export default App;

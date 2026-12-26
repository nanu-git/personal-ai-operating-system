
import { useState, type FormEvent } from "react";
import { ArrowUp, Bot, Loader2, User } from "lucide-react";
import { askQuestion } from "../../services/api";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
}

export default function ChatPanel() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || loading) return;

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: trimmedQuestion,
    };

    setMessages((previous) => [...previous, userMessage]);
    setQuestion("");
    setLoading(true);
    setError("");

    try {
      const result = await askQuestion({
        question: trimmedQuestion,
        conversation_id: conversationId,
      });

      setConversationId(result.conversation_id);

      const assistantMessage: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: result.answer,
      };

      setMessages((previous) => [...previous, assistantMessage]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong. Please try again.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex-1 overflow-y-auto px-4 py-8 sm:px-8">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <div className="mb-5 rounded-2xl border border-violet-400/20 bg-violet-500/10 p-4">
              <Bot size={34} className="text-violet-400" />
            </div>

            <h1 className="text-2xl font-semibold text-white">
              How can I help you today?
            </h1>

            <p className="mt-2 max-w-md text-sm leading-6 text-gray-500">
              Ask questions about your documents, explore your knowledge,
              or get help with your work.
            </p>
          </div>
        ) : (
          <div className="mx-auto max-w-3xl space-y-7">
            {messages.map((message) => (
              <div key={message.id} className="flex gap-4">
                <div
                  className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
                    message.role === "assistant"
                      ? "bg-violet-600/20 text-violet-400"
                      : "bg-white/10 text-gray-300"
                  }`}
                >
                  {message.role === "assistant" ? (
                    <Bot size={19} />
                  ) : (
                    <User size={19} />
                  )}
                </div>

                <div className="min-w-0 flex-1 pt-1">
                  <p className="mb-2 text-xs font-semibold text-gray-400">
                    {message.role === "assistant" ? "PAIOS" : "You"}
                  </p>

                  <p className="whitespace-pre-wrap text-sm leading-7 text-gray-200">
                    {message.content}
                  </p>
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex items-center gap-3 text-sm text-gray-400">
                <Loader2 size={18} className="animate-spin text-violet-400" />
                PAIOS is thinking...
              </div>
            )}
          </div>
        )}
      </div>

      {error && (
        <div className="mx-auto mb-3 w-full max-w-3xl rounded-lg border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      <div className="px-4 pb-6 sm:px-8">
        <form
          onSubmit={handleSubmit}
          className="mx-auto flex max-w-3xl items-end gap-3 rounded-2xl border border-white/10 bg-[#15161d] p-3 shadow-lg focus-within:border-violet-500/50"
        >
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
            placeholder="Message your personal AI assistant..."
            rows={2}
            disabled={loading}
            className="max-h-40 min-h-12 flex-1 resize-y bg-transparent px-2 py-3 text-sm text-white outline-none placeholder:text-gray-600 disabled:opacity-50"
          />

          <button
            type="submit"
            disabled={!question.trim() || loading}
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-600 text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-40"
            aria-label="Send message"
          >
            {loading ? (
              <Loader2 size={18} className="animate-spin" />
            ) : (
              <ArrowUp size={19} />
            )}
          </button>
        </form>

        <p className="mt-3 text-center text-xs text-gray-600">
          Powered by your local AI engine · Ollama Qwen3
        </p>
      </div>
    </div>
  );
}

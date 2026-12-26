
export interface QuestionRequest {
  question: string;
  conversation_id?: string;
}

export interface QuestionResponse {
  conversation_id: string;
  question: string;
  answer: string;
  sources: Array<Record<string, unknown>>;
}

export async function askQuestion(
  payload: QuestionRequest,
): Promise<QuestionResponse> {
  const response = await fetch("/api/v1/questions/ask", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => null);

    throw new Error(
      error?.error?.message ??
        error?.detail ??
        `Request failed with status ${response.status}`,
    );
  }

  return response.json() as Promise<QuestionResponse>;
}

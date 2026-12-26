import { API_BASE_URL } from "./config";
import type { Conversation, ExecutionView, SseEvent } from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(
  token: string,
  path: string,
  init?: RequestInit,
): Promise<T> {
  const resp = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(init?.body && !(init.body instanceof FormData)
        ? { "Content-Type": "application/json" }
        : {}),
      ...init?.headers,
    },
  });
  if (!resp.ok) {
    const detail = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new ApiError(resp.status, detail.detail ?? resp.statusText);
  }
  return resp.json() as Promise<T>;
}

export function sendMessage(
  token: string,
  body: { request_id: string; message: string; conversation_id?: string | null },
): Promise<ExecutionView> {
  return request<ExecutionView>(token, "/messages", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function replyToClarification(
  token: string,
  executionId: string,
  answer: string,
): Promise<ExecutionView> {
  return request<ExecutionView>(token, `/executions/${executionId}/clarifications`, {
    method: "POST",
    body: JSON.stringify({ answer }),
  });
}

export function listConversations(token: string): Promise<Conversation[]> {
  return request<Conversation[]>(token, "/conversations");
}

export function submitFeedback(
  token: string,
  body: { execution_id: string; helpful: boolean; comment?: string | null },
): Promise<unknown> {
  return request(token, "/feedback", { method: "POST", body: JSON.stringify(body) });
}

export function uploadDocument(
  token: string,
  file: File,
  params: { document_id: string; title: string; shared?: boolean },
): Promise<unknown> {
  const form = new FormData();
  form.append("file", file);
  const query = new URLSearchParams({
    document_id: params.document_id,
    title: params.title,
    shared: String(params.shared ?? false),
  });
  return request(token, `/documents?${query}`, { method: "POST", body: form });
}

/** Parses one or more complete "event: x\ndata: {...}\n\n" frames out of a buffer,
 * returning the parsed events and whatever incomplete tail remains. */
export function parseSseChunk(buffer: string): { events: SseEvent[]; rest: string } {
  const frames = buffer.split("\n\n");
  const rest = frames.pop() ?? "";
  const events: SseEvent[] = [];
  for (const frame of frames) {
    const dataLine = frame.split("\n").find((line) => line.startsWith("data: "));
    if (!dataLine) continue;
    events.push(JSON.parse(dataLine.slice("data: ".length)) as SseEvent);
  }
  return { events, rest };
}

export async function* streamMessage(
  token: string,
  body: { request_id: string; message: string; conversation_id?: string | null },
  signal?: AbortSignal,
): AsyncGenerator<SseEvent> {
  const resp = await fetch(`${API_BASE_URL}/messages?stream=true`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
    signal,
  });
  if (!resp.ok || !resp.body) {
    const detail = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new ApiError(resp.status, detail.detail ?? resp.statusText);
  }
  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const { events, rest } = parseSseChunk(buffer);
    buffer = rest;
    for (const event of events) yield event;
  }
}

import { aiKeyHeaders } from "./ai-key";

export type Policy = {
  id: string;
  title: string;
  insurer: string;
  category: "health" | "term" | "other";
  source_url: string | null;
  page_count: number;
  /** The version of the policy, as printed on it. */
  uin: string | null;
};

export type Contact = {
  name?: string;
  website: string | null;
  helpline: string | null;
  email: string | null;
};

export type PolicyDetail = Policy & {
  has_pdf: boolean;
  ready_questions: string[];
  contact: Contact | null;
};

export type PointKind =
  | "covered"
  | "waiting_period"
  | "exclusion"
  | "limit"
  | "co_payment"
  | "condition"
  | "information";

export type Point = { kind: PointKind; text: string; page: number; clause: string; quote: string };

export type Answer = {
  status: "answered" | "not_found" | "off_topic" | "unverified";
  summary: string;
  points: Point[];
  removed_points: number;
  disclaimer: string;
};

export type Upload = { id: string; token: string; expires_in_minutes: number };
export type Me = { email: string; is_admin: boolean; favourites: string[] };

export type AnswerEvent =
  | { type: "searching" }
  | { type: "reading"; pages: number[] }
  | { type: "waiting"; seconds: number }
  | { type: "point"; point: Point }
  | { type: "answer"; answer: Answer }
  | { type: "error"; detail: string };

export type Info = { ai_provider: string; upload_minutes: number };

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status = 0,
  ) {
    super(message);
  }
}

const FAILED = "Something went wrong on our side. Please try again.";

async function send(path: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, init);
  } catch {
    throw new ApiError("The connection was lost. Check your internet and try again.");
  }
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    // A form that fails validation gives a list with one entry for each wrong field.
    const first = Array.isArray(detail) ? `${detail[0]?.loc?.at(-1)}: ${detail[0]?.msg}` : detail;
    throw new ApiError(typeof first === "string" ? first : FAILED, response.status);
  }
  return response;
}

/** Calls the backend from the browser and turns every failure into a readable message. */
export async function request<T = void>(path: string, init?: RequestInit): Promise<T> {
  const response = await send(path, init);
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T);
}

export const jsonBody = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

/** Asks a question and yields each event as its line arrives. */
export async function* streamAnswer(id: string, question: string, token?: string) {
  const response = await send(`/documents/${id}/ask/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...aiKeyHeaders(),
      ...(token && { "X-Upload-Token": token }),
    },
    body: JSON.stringify({ question }),
  });
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let waiting = ""; // a line can arrive in two halves
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) return;
      const lines = (waiting + value).split("\n");
      waiting = lines.pop() ?? "";
      for (const line of lines) if (line) yield JSON.parse(line) as AnswerEvent;
    }
  } catch {
    throw new ApiError("The connection was lost while answering. Please ask again.");
  }
}

export function uploadPolicy(file: File) {
  const form = new FormData();
  form.append("file", file);
  return request<Upload>("/uploads", { method: "POST", body: form, headers: aiKeyHeaders() });
}

export function deleteUpload({ id, token }: Upload, options?: { keepalive: boolean }) {
  return request<void>(`/uploads/${id}`, {
    method: "DELETE",
    headers: { "X-Upload-Token": token },
    ...options,
  });
}

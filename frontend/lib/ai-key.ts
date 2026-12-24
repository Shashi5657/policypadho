export type Provider = "groq" | "gemini";
export type AiKey = { provider: Provider; key: string };

/**
 * The visitor's own API key. sessionStorage belongs to this tab only and is emptied by the browser
 * when the tab closes. The key is sent with each question and never saved on the server.
 */
const NAME = "ai-key";
const listeners = new Set<() => void>();
let cachedText: string | null = null;
let cached: AiKey | null = null;

export function readAiKey(): AiKey | null {
  let text: string | null = null;
  try {
    text = sessionStorage.getItem(NAME);
  } catch {}
  if (text !== cachedText) {
    cachedText = text;
    cached = text ? (JSON.parse(text) as AiKey) : null;
  }
  return cached; // the same object until it changes, as useSyncExternalStore needs
}

export function saveAiKey(value: AiKey | null) {
  if (value) sessionStorage.setItem(NAME, JSON.stringify(value));
  else sessionStorage.removeItem(NAME);
  listeners.forEach((listener) => listener());
}

export function onAiKeyChange(listener: () => void) {
  listeners.add(listener);
  return () => void listeners.delete(listener);
}

export function aiKeyHeaders(): Record<string, string> {
  const own = readAiKey();
  return own ? { "X-AI-Provider": own.provider, "X-AI-Key": own.key } : {};
}

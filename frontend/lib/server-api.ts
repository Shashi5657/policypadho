import "server-only";
import type { Info, Policy, PolicyDetail } from "./api";

const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

/** Runs on the Next.js server. Returns null when the backend is down or has no such item. */
async function read<T>(path: string): Promise<T | null> {
  try {
    const response = await fetch(`${API_URL}${path}`, { cache: "no-store" });
    return response.ok ? ((await response.json()) as T) : null;
  } catch {
    return null;
  }
}

export const getPolicies = () => read<Policy[]>("/policies");
export const getPolicy = (id: string) => read<PolicyDetail>(`/policies/${encodeURIComponent(id)}`);
export const getInfo = () => read<Info>("/info");

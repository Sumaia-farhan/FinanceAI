import { redirect } from "next/navigation";
import { supabaseConfig } from "./supabase/config";
import { serverSupabase } from "./supabase/server";

export class FinanceApiError extends Error {
  constructor(message: string, public readonly status = 503) {
    super(message);
  }
}

type ApiOptions = { method: string; body?: object; form?: FormData; idempotencyKey?: string; timeoutMs?: number };

export async function financeResponse(path: string, init?: ApiOptions): Promise<Response> {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "");
  if (!base || !supabaseConfig()) {
    throw new FinanceApiError("Account services are currently unavailable.");
  }
  const supabase = await serverSupabase();
  // The session supplies a bearer token. FastAPI verifies it before using any identity claims.
  const { data: { session } } = await supabase.auth.getSession();
  if (!session) redirect("/auth/sign-in");

  let response: Response;
  try {
    response = await fetch(base + path, {
      cache: "no-store",
      method: init?.method,
      body: init?.form ?? (init?.body && JSON.stringify(init.body)),
      headers: {
        Authorization: `Bearer ${session.access_token}`,
        ...(init?.body ? { "Content-Type": "application/json" } : {}),
        ...(init?.idempotencyKey ? { "Idempotency-Key": init.idempotencyKey } : {}),
      },
      signal: AbortSignal.timeout(init?.timeoutMs ?? 10000),
    });
  } catch {
    throw new FinanceApiError("The FinanceAI API is temporarily unavailable.");
  }
  if (response.status === 401) redirect("/auth/sign-in");
  if (!response.ok) {
    const result = await response.json().catch(() => null);
    const details = result?.error?.details as { field: string; reason: string }[] | undefined;
    const message = details?.map(({ field, reason }) => [field, reason].filter(Boolean).join(" - ")).join(" ");
    throw new FinanceApiError(message || result?.error?.message || "The request could not be completed.", response.status);
  }
  return response;
}

export async function financeEnvelope<T>(path: string, init?: ApiOptions): Promise<T> {
  const response = await financeResponse(path, init);
  return await response.json() as T;
}

export async function financeApi<T>(path: string, init?: ApiOptions): Promise<T> {
  return (await financeEnvelope<{ data: T }>(path, init)).data;
}

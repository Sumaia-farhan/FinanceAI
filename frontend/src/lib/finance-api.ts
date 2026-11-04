import { redirect } from "next/navigation";
import { supabaseConfig } from "./supabase/config";
import { serverSupabase } from "./supabase/server";

export class FinanceApiError extends Error {}

export async function financeApi<T>(path: string, init?: { method: string; body: object }): Promise<T> {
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
      body: init && JSON.stringify(init.body),
      headers: {
        Authorization: `Bearer ${session.access_token}`,
        ...(init ? { "Content-Type": "application/json" } : {}),
      },
      signal: AbortSignal.timeout(10000),
    });
  } catch {
    throw new FinanceApiError("The FinanceAI API is temporarily unavailable.");
  }
  if (response.status === 401) redirect("/auth/sign-in");
  const result = await response.json().catch(() => null);
  if (!response.ok || !result || typeof result !== "object" || !("data" in result)) {
    const details = result?.error?.details as { field: string; reason: string }[] | undefined;
    const message = details?.map(({ field, reason }) => [field, reason].filter(Boolean).join(" - ")).join(" ");
    throw new FinanceApiError(message || result?.error?.message || "The request could not be completed.");
  }
  return result.data as T;
}

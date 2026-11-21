"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import type { FormState } from "@/features/auth/actions";
import { financeApi, financeResponse, FinanceApiError } from "@/lib/finance-api";

export async function sendMessage(
  orgId: string, conversationId: string | null, _state: FormState, form: FormData,
): Promise<FormState> {
  const id = encodeURIComponent(orgId);
  const from = String(form.get("from") ?? "");
  const to = String(form.get("to") ?? "");
  let result: { conversation_id: string };
  try {
    result = await financeApi(`/organizations/${id}/ai/chat`, {
      method: "POST", timeoutMs: 65000, body: { conversation_id: conversationId,
        message: String(form.get("message") ?? ""), from: from || null, to: to || null },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  revalidatePath(`/dashboard/${id}/assistant`);
  redirect(`/dashboard/${id}/assistant?conversation=${result.conversation_id}`);
}

export async function archiveThread(orgId: string, conversationId: string) {
  const id = encodeURIComponent(orgId);
  await financeResponse(`/organizations/${id}/ai/conversations/${encodeURIComponent(conversationId)}`, {
    method: "DELETE",
  });
  revalidatePath(`/dashboard/${id}/assistant`);
  redirect(`/dashboard/${id}/assistant`);
}


export type CategorySuggestion = { category_name?: string | null; reason?: string; error?: string };

export async function suggestCategory(
  orgId: string, _previous: CategorySuggestion, form: FormData,
): Promise<CategorySuggestion> {
  try {
    return await financeApi<CategorySuggestion>(`/organizations/${encodeURIComponent(orgId)}/ai/categorize`, {
      method: "POST", timeoutMs: 65000, body: { description: String(form.get("description") ?? "") },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
}

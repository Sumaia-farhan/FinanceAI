"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import type { FormState } from "@/features/auth/actions";
import { financeApi, FinanceApiError } from "@/lib/finance-api";
import { transactionFilters } from "./filters";

const uuid = /^[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-[\da-f]{4}-[\da-f]{12}$/i;

export async function saveTransaction(
  orgId: string, txId: string | null, query: string, key: string,
  _previous: FormState, form: FormData,
): Promise<FormState> {
  if (!uuid.test(orgId) || (txId !== null && !uuid.test(txId))) return { error: "Invalid transaction." };
  const path = `/organizations/${orgId}/transactions${txId ? `/${txId}` : ""}`;
  try {
    await financeApi(path, {
      method: txId ? "PATCH" : "POST",
      idempotencyKey: txId ? undefined : key,
      body: {
        type: String(form.get("type") ?? ""),
        amount: String(form.get("amount") ?? ""),
        occurred_on: String(form.get("occurred_on") ?? ""),
        category_id: String(form.get("category_id") ?? "") || null,
        description: String(form.get("description") ?? ""),
        merchant: String(form.get("merchant") ?? "").trim() || null,
      },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  const dashboard = `/dashboard/${orgId}`;
  revalidatePath(dashboard);
  const filters = transactionFilters(new URLSearchParams(query), true);
  filters.set("result", txId ? "updated" : "created");
  redirect(`${dashboard}/transactions?${filters}`);
}

export async function voidTransaction(
  orgId: string, txId: string, query: string, _previous: FormState, form: FormData,
): Promise<FormState> {
  if (!uuid.test(orgId) || !uuid.test(txId)) return { error: "Invalid transaction." };
  try {
    await financeApi(`/organizations/${orgId}/transactions/${txId}/void`, {
      method: "POST", body: { reason: String(form.get("reason") ?? "") },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  const dashboard = `/dashboard/${orgId}`;
  revalidatePath(dashboard);
  const filters = transactionFilters(new URLSearchParams(query), true);
  filters.set("result", "voided");
  redirect(`${dashboard}/transactions?${filters}`);
}

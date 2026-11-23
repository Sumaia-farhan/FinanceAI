"use server";

import { revalidatePath } from "next/cache";
import type { FormState } from "@/features/auth/actions";
import { financeApi, financeResponse, FinanceApiError } from "@/lib/finance-api";

export async function changeReceipt(
  orgId: string, receiptId: string | null, _previous: FormState, form: FormData,
): Promise<FormState> {
  const scope = encodeURIComponent(orgId);
  const prefix = `/organizations/${scope}/receipts`;
  try {
    await financeResponse(
      receiptId ? `${prefix}/${encodeURIComponent(receiptId)}/retry` : prefix,
      receiptId ? { method: "POST" } : { method: "POST", form },
    );
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  revalidatePath(`/dashboard/${scope}/receipts`);
  return { success: receiptId ? "Receipt requeued." : "Receipt submitted." };
}


export async function reviewReceipt(
  orgId: string, receiptId: string, operation: "extract" | "approve" | "reject",
  _previous: FormState, form: FormData,
): Promise<FormState> {
  const scope = encodeURIComponent(orgId);
  try {
    await financeApi(`/organizations/${scope}/receipts/${encodeURIComponent(receiptId)}/${operation}`, {
      method: "POST",
      body: operation === "approve" ? {
        amount: String(form.get("amount") ?? ""), occurred_on: String(form.get("occurred_on") ?? ""),
        merchant: String(form.get("merchant") ?? ""), category_id: String(form.get("category_id") ?? ""),
      } : undefined,
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  revalidatePath(`/dashboard/${scope}`);
  return { success: { extract: "Extraction queued.", approve: "Expense posted.", reject: "Receipt rejected." }[operation] };
}

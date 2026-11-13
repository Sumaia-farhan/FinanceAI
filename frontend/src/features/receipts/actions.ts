"use server";

import { revalidatePath } from "next/cache";
import type { FormState } from "@/features/auth/actions";
import { financeResponse, FinanceApiError } from "@/lib/finance-api";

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

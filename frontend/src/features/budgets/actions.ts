"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import type { FormState } from "@/features/auth/actions";
import { financeResponse, FinanceApiError } from "@/lib/finance-api";

export async function changeBudget(
  orgId: string, month: string, budgetId: string | null, operation: "save" | "remove",
  _previous: FormState, form: FormData,
): Promise<FormState> {
  const path = `/organizations/${encodeURIComponent(orgId)}/budgets${budgetId ? `/${encodeURIComponent(budgetId)}` : ""}`;
  const limit = String(form.get("limit_amount") ?? "");
  if (operation === "remove" && !budgetId) return { error: "Choose a budget to remove." };
  try {
    if (operation === "remove") {
      await financeResponse(path, { method: "DELETE" });
    } else {
      await financeResponse(path, {
        method: budgetId ? "PATCH" : "POST",
        body: budgetId ? { limit_amount: limit } : {
          limit_amount: limit, month, category_id: String(form.get("category_id") ?? ""),
        },
      });
    }
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  const dashboard = `/dashboard/${encodeURIComponent(orgId)}`;
  revalidatePath(dashboard);
  const query = new URLSearchParams({ month: month.slice(0, 7), result: operation === "remove" ? "removed" : "saved" });
  redirect(`${dashboard}/budgets?${query}`);
}

"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import type { FormState } from "@/features/auth/actions";
import { financeApi, FinanceApiError } from "@/lib/finance-api";
import type { ReportDetail } from "./types";

export async function generateReport(
  orgId: string, _previous: FormState, form: FormData,
): Promise<FormState> {
  const id = encodeURIComponent(orgId);
  let report: ReportDetail;
  try {
    report = await financeApi<ReportDetail>(`/organizations/${id}/reports`, {
      method: "POST", body: { from: String(form.get("from") ?? ""), to: String(form.get("to") ?? ""),
        kind: String(form.get("kind") ?? "custom") },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  revalidatePath(`/dashboard/${id}/reports`);
  redirect(`/dashboard/${id}/reports/${report.id}`);
}

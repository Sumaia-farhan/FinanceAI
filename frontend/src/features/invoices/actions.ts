"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import type { FormState } from "@/features/auth/actions";
import { financeApi, FinanceApiError } from "@/lib/finance-api";
import type { InvoiceDetail } from "./types";

export async function saveDraft(
  orgId: string, invoiceId: string | null, key: string,
  _previous: FormState, form: FormData,
): Promise<FormState> {
  const rawItems = String(form.get("items") ?? "");
  if (rawItems.length > 70_000) return { error: "The invoice lines are too large." };
  let items: unknown;
  try {
    items = JSON.parse(rawItems);
  } catch {
    return { error: "Review the invoice lines and try again." };
  }
  if (!Array.isArray(items)) return { error: "Add at least one invoice line." };

  const scope = encodeURIComponent(orgId);
  let invoice: InvoiceDetail;
  try {
    invoice = await financeApi<InvoiceDetail>(
      `/organizations/${scope}/invoices${invoiceId ? `/${encodeURIComponent(invoiceId)}` : ""}`, {
        method: invoiceId ? "PATCH" : "POST",
        idempotencyKey: invoiceId ? undefined : key,
        body: {
          customer_name: String(form.get("customer_name") ?? ""),
          customer_email: String(form.get("customer_email") ?? "").trim() || null,
          due_on: String(form.get("due_on") ?? ""),
          notes: String(form.get("notes") ?? "").trim() || null,
          items,
        },
      },
    );
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  revalidatePath(`/dashboard/${scope}/invoices`);
  redirect(`/dashboard/${scope}/invoices/${invoice.id}?result=saved`);
}

export async function issueInvoice(
  orgId: string, invoiceId: string,
): Promise<FormState> {
  const scope = encodeURIComponent(orgId);
  const id = encodeURIComponent(invoiceId);
  try {
    await financeApi(`/organizations/${scope}/invoices/${id}/issue`, { method: "POST" });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  revalidatePath(`/dashboard/${scope}/invoices`);
  redirect(`/dashboard/${scope}/invoices/${id}?result=issued`);
}

"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { financeApi, FinanceApiError } from "@/lib/finance-api";
import type { FormState } from "@/features/auth/actions";
import type { Workspace } from "./types";

export async function saveProfile(_previous: FormState, form: FormData): Promise<FormState> {
  try {
    await financeApi("/me", {
      method: "PATCH",
      body: { full_name: String(form.get("full_name") ?? "") },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  revalidatePath("/onboarding");
  return { success: "Profile saved." };
}

export async function createWorkspace(_previous: FormState, form: FormData): Promise<FormState> {
  let workspace: Workspace;
  try {
    workspace = await financeApi<Workspace>("/organizations", {
      method: "POST",
      body: {
        name: String(form.get("name") ?? ""),
        timezone: String(form.get("timezone") ?? ""),
        currency: String(form.get("currency") ?? "").toUpperCase(),
        opening_date: String(form.get("opening_date") ?? ""),
        opening_balance: String(form.get("opening_balance") ?? ""),
      },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  redirect(`/dashboard/${workspace.id}`);
}

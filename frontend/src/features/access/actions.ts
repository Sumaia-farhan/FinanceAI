"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import type { FormState } from "@/features/auth/actions";
import { financeApi, financeResponse, FinanceApiError } from "@/lib/finance-api";

export type AccessState = FormState & { link?: string };

export async function inviteMember(orgId: string, _state: AccessState, form: FormData): Promise<AccessState> {
  const origin = process.env.APP_URL;
  if (!origin) return { error: "Invitation links are unavailable." };
  try {
    const invite = await financeApi<{ token: string }>(`/organizations/${encodeURIComponent(orgId)}/invitations`, {
      method: "POST", body: { email: String(form.get("email") ?? ""), role: String(form.get("role") ?? "") },
    });
    const url = new URL("/join", origin);
    url.hash = new URLSearchParams({ token: invite.token }).toString();
    revalidatePath(`/dashboard/${encodeURIComponent(orgId)}/access`);
    return { link: url.href };
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
}

export async function updateMember(
  orgId: string, memberId: string, _state: AccessState, form: FormData,
): Promise<AccessState> {
  const scope = encodeURIComponent(orgId);
  try {
    await financeResponse(`/organizations/${scope}/members/${encodeURIComponent(memberId)}`, {
      method: form.get("operation") === "remove" ? "DELETE" : "PATCH",
      body: form.get("operation") === "remove" ? undefined : { role: String(form.get("role") ?? "") },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  revalidatePath(`/dashboard/${scope}/access`);
  return { success: "Membership updated." };
}

export async function joinWorkspace(_state: AccessState, form: FormData): Promise<AccessState> {
  let workspace: { org_id: string };
  try {
    workspace = await financeApi<{ org_id: string }>("/invitations/accept", {
      method: "POST", body: { token: String(form.get("token") ?? "") },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  redirect(`/dashboard/${workspace.org_id}`);
}


export async function updateAiSettings(orgId: string, _state: AccessState, form: FormData): Promise<AccessState> {
  const scope = encodeURIComponent(orgId);
  const limit = String(form.get("limit") ?? "");
  if (!/^\d{1,4}$/.test(limit) || Number(limit) > 1000) return { error: "Choose a daily limit from 0 to 1000." };
  try {
    await financeApi(`/organizations/${scope}`, {
      method: "PATCH", body: { ai_enabled: form.get("enabled") === "on", ai_daily_limit: Number(limit) },
    });
  } catch (error) {
    if (error instanceof FinanceApiError) return { error: error.message };
    throw error;
  }
  revalidatePath(`/dashboard/${scope}/access`);
  return { success: "AI settings saved." };
}

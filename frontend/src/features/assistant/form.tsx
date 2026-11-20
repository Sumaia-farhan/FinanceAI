"use client";

import { useActionState } from "react";
import type { FormState } from "@/features/auth/actions";
import { sendMessage } from "./actions";

export function AssistantForm({ orgId, conversationId }: { orgId: string; conversationId: string | null }) {
  const [state, action, pending] = useActionState(sendMessage.bind(null, orgId, conversationId), {} as FormState);
  const field = "mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2";
  return <form action={action} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 text-sm">
    <label className="block">Financial question<textarea className={field} name="message" required
      placeholder="How much did we spend this month?" maxLength={2000} rows={3} /></label>
    <div className="grid gap-3 sm:grid-cols-2">
      <label>From (optional)<input className={field} name="from" type="date" /></label>
      <label>To (optional)<input className={field} name="to" type="date" /></label>
    </div>
    {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
    <button className="rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50" disabled={pending}>
      {pending ? "Checking workspace records..." : "Ask FinanceAI"}
    </button>
  </form>;
}

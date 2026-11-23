"use client";

import { useActionState } from "react";
import type { FormState } from "@/features/auth/actions";
import { generateReport, requestNarrative } from "./actions";

export function ReportForm({ orgId, today }: { orgId: string; today: string }) {
  const [state, action, pending] = useActionState(generateReport.bind(null, orgId), {} as FormState);
  const field = "mt-1 block rounded-lg border border-slate-300 bg-white px-3 py-2";
  return (
    <form action={action} className="flex flex-wrap items-end gap-3 text-sm">
      <label>From<input className={field} name="from" type="date" defaultValue={`${today.slice(0, 7)}-01`} required /></label>
      <label>To<input className={field} name="to" type="date" defaultValue={today} required /></label>
      <label>Period type<select className={field} name="kind"><option value="custom">Custom dates</option>
        <option value="monthly">Full calendar month</option></select></label>
      <button disabled={pending} className="rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50">
        {pending ? "Saving..." : "Save report snapshot"}
      </button>
      {state.error && <p role="alert" className="w-full text-red-700">{state.error}</p>}
    </form>
  );
}


export function NarrativeRequest({ orgId, reportId }: { orgId: string; reportId: string }) {
  const [state, action, pending] = useActionState(requestNarrative.bind(null, orgId, reportId), {} as FormState);
  return <form action={action} className="space-y-2 text-sm">
    <button disabled={pending} className="rounded border border-teal-700 px-3 py-2 text-teal-800">Request AI narrative</button>
    {state.error && <p role="alert">{state.error}</p>}
    {state.success && <p role="status">{state.success}</p>}
  </form>;
}

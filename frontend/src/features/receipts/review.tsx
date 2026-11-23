"use client";

import { useActionState } from "react";
import type { FormState } from "@/features/auth/actions";
import type { Category } from "@/features/workspace/categories";
import { reviewReceipt } from "./actions";

export function ReceiptReview({ orgId, receiptId, categories, draft, aiAvailable }: {
  orgId: string; receiptId: string; categories: Category[];
  draft?: { merchant?: string; date?: string; total?: string; currency?: string } | null;
  aiAvailable: boolean;
}) {
  const [approval, approve, approving] = useActionState(
    reviewReceipt.bind(null, orgId, receiptId, "approve"), {} as FormState,
  );
  const [extraction, extract, extracting] = useActionState(
    reviewReceipt.bind(null, orgId, receiptId, "extract"), {} as FormState,
  );
  const [rejection, reject, rejecting] = useActionState(
    reviewReceipt.bind(null, orgId, receiptId, "reject"), {} as FormState,
  );
  const field = "mt-1 block rounded-lg border border-slate-300 bg-white px-3 py-2";

  return <div className="space-y-4 text-sm">
    {aiAvailable && <form action={extract}>
      <button className="text-teal-800 underline" disabled={extracting}>Extract with OpenRouter</button>
      {extraction.error && <p role="alert">{extraction.error}</p>}
      {extraction.success && <p role="status">{extraction.success}</p>}
    </form>}
    <details>
      <summary className="w-fit cursor-pointer text-teal-800 underline">Review and post expense</summary>
      <form action={approve} className="mt-3 space-y-3">
        {draft && <p>Check the extracted fields against the receipt. {draft.currency && `Detected currency: ${draft.currency}.`}</p>}
        <div className="grid gap-2 sm:grid-cols-2">
          <label>Merchant<input className={field} name="merchant" defaultValue={draft?.merchant ?? ""} required maxLength={150} /></label>
          <label>Receipt date<input className={field} type="date" name="occurred_on" defaultValue={draft?.date ?? ""} required /></label>
          <label>Amount in workspace currency<input className={field} name="amount" inputMode="decimal" defaultValue={draft?.total ?? ""} required /></label>
          <label>Expense category<select className={field} name="category_id" required defaultValue="">
            <option value="">Select category</option>{categories.map((category) =>
              <option key={category.id} value={category.id}>{category.name}</option>)}</select></label>
        </div>
        {approval.error && <p role="alert">{approval.error}</p>}
        {approval.success && <p role="status">{approval.success}</p>}
        <button className="rounded bg-teal-800 px-3 py-2 font-semibold text-white" disabled={approving}>Approve and post</button>
      </form>
    </details>
    <form action={reject}>
      <button className="text-red-800 underline" disabled={rejecting} onClick={(event) => {
        if (!window.confirm("Reject this receipt?")) event.preventDefault();
      }}>Reject receipt</button>
      {rejection.error && <p role="alert">{rejection.error}</p>}
    </form>
  </div>;
}

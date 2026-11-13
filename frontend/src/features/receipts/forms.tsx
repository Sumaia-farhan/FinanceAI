"use client";

import { useActionState } from "react";
import type { FormState } from "@/features/auth/actions";
import { changeReceipt } from "./actions";

export function ReceiptForm({ orgId, receiptId }: { orgId: string; receiptId?: string }) {
  const [state, action, pending] = useActionState(changeReceipt.bind(null, orgId, receiptId ?? null), {} as FormState);
  return (
    <form action={action} className="space-y-3 text-sm">
      {!receiptId && <label className="block">Receipt image (JPEG, PNG or WebP, up to 5 MB)
        <input className="mt-2 block w-full" type="file" name="image" accept="image/jpeg,image/png,image/webp" required />
      </label>}
      {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
      {state.success && <p role="status" className="text-teal-800">{state.success}</p>}
      <button disabled={pending} className="rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50">
        {pending ? "Submitting..." : receiptId ? "Retry processing" : "Upload receipt"}
      </button>
    </form>
  );
}

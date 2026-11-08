"use client";

import { useActionState, useState } from "react";
import type { FormState } from "@/features/auth/actions";
import type { Category } from "@/features/workspace/categories";
import { changeBudget } from "./actions";
import type { Budget } from "./types";

const field = "mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2";

export function BudgetForm({ orgId, month, categories, existing }: {
  orgId: string; month: string; categories: Category[]; existing?: Budget;
}) {
  const [limit, setLimit] = useState(existing?.limit_amount ?? "");
  const [category, setCategory] = useState("");
  const [state, action, pending] = useActionState(
    changeBudget.bind(null, orgId, month, existing?.id ?? null, "save"), {} as FormState,
  );
  const [removeState, removeAction, removing] = useActionState(
    changeBudget.bind(null, orgId, month, existing?.id ?? null, "remove"), {} as FormState,
  );

  return (
    <div className="text-sm">
      {!existing && categories.length === 0 ? <p>All active expense categories already have a budget for this month, or none are available.</p> : (
        <form action={action} className="grid gap-3">
          {existing ? <p>{existing.category_name}</p> : (
            <label>Expense category
              <select className={field} name="category_id" value={category}
                onChange={(event) => setCategory(event.target.value)} required>
                <option value="">Select a category</option>
                {categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
            </label>
          )}
          <label>Monthly spending limit
            <input className={field} name="limit_amount" inputMode="decimal" value={limit}
              onChange={(event) => setLimit(event.target.value)} placeholder="0.00" maxLength={19} required />
          </label>
          {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
          <button disabled={pending} className="w-fit rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50">
            {pending ? "Saving..." : existing ? "Save limit" : "Add budget"}
          </button>
        </form>
      )}
      {existing && (
        <details className="mt-5 border-t border-slate-200 pt-4">
          <summary className="cursor-pointer text-red-800">Remove budget</summary>
          <form action={removeAction} className="mt-3 space-y-2">
            <p>Remove this spending limit for the selected month?</p>
            {removeState.error && <p role="alert" className="text-red-700">{removeState.error}</p>}
            <button disabled={removing} className="rounded-lg border border-red-300 px-3 py-2 text-red-800">
              {removing ? "Removing..." : "Confirm removal"}
            </button>
          </form>
        </details>
      )}
    </div>
  );
}

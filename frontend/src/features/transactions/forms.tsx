"use client";

import { useActionState, useState } from "react";
import type { FormState } from "@/features/auth/actions";
import type { Category } from "@/features/workspace/categories";
import type { Transaction } from "./types";
import { saveTransaction, voidTransaction } from "./actions";

const field = "mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2";

export function TransactionForm({ orgId, keyValue, query, categories, transaction, defaultDate }: {
  orgId: string; keyValue: string; query: string; categories: Category[];
  transaction?: Transaction; defaultDate: string;
}) {
  const [state, action, pending] = useActionState(
    saveTransaction.bind(null, orgId, transaction?.id ?? null, query, keyValue), {} as FormState,
  );
  const [kind, setKind] = useState<Transaction["type"]>(transaction?.type ?? "expense");
  const [category, setCategory] = useState(transaction?.category_id ?? "");
  const [amount, setAmount] = useState(transaction?.amount ?? "");
  const [date, setDate] = useState(transaction?.occurred_on ?? defaultDate);
  const [description, setDescription] = useState(transaction?.description ?? "");
  const [merchant, setMerchant] = useState(transaction?.merchant ?? "");
  const choices = categories.filter((item) =>
    item.type === kind && (!item.archived_at || item.id === transaction?.category_id),
  );

  return (
    <form action={action} className="grid gap-3 text-sm">
      <label>Type
        <select className={field} name="type" value={kind} onChange={(event) => {
          setKind(event.target.value === "income" ? "income" : "expense");
          setCategory("");
        }}>
          <option value="expense">Expense</option><option value="income">Income</option>
        </select>
      </label>
      <label>Amount
        <input className={field} name="amount" inputMode="decimal" value={amount}
          onChange={(event) => setAmount(event.target.value)} placeholder="0.00" required maxLength={19} />
      </label>
      <label>Date
        <input className={field} name="occurred_on" type="date" value={date}
          onChange={(event) => setDate(event.target.value)} required />
      </label>
      <label>Category
        <select className={field} name="category_id" value={category} onChange={(event) => setCategory(event.target.value)}>
          <option value="">Uncategorized</option>
          {choices.map((item) => <option key={item.id} value={item.id}>{item.name}{item.archived_at ? " (archived)" : ""}</option>)}
        </select>
      </label>
      <label>Description
        <input className={field} name="description" value={description}
          onChange={(event) => setDescription(event.target.value)} required maxLength={300} />
      </label>
      <label>Merchant (optional)
        <input className={field} name="merchant" value={merchant}
          onChange={(event) => setMerchant(event.target.value)} maxLength={150} />
      </label>
      {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
      <button disabled={pending} className="w-fit rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50">
        {pending ? "Saving..." : transaction ? "Save changes" : "Add transaction"}
      </button>
    </form>
  );
}

export function VoidForm({ orgId, txId, query }: { orgId: string; txId: string; query: string }) {
  const [state, action, pending] = useActionState(voidTransaction.bind(null, orgId, txId, query), {} as FormState);
  return (
    <details className="mt-5 border-t border-slate-200 pt-4 text-sm">
      <summary className="cursor-pointer font-medium text-red-800">Void transaction</summary>
      <form action={action} className="mt-3 grid gap-3">
        <label>Reason<input className={field} name="reason" required maxLength={300} /></label>
        {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
        <button disabled={pending} className="w-fit rounded-lg border border-red-300 px-3 py-2 text-red-800">
          {pending ? "Voiding..." : "Confirm void"}
        </button>
      </form>
    </details>
  );
}

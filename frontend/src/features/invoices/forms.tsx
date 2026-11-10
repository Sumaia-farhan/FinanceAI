"use client";

import { useActionState, useState } from "react";
import type { FormState } from "@/features/auth/actions";
import { issueInvoice, saveDraft } from "./actions";
import type { InvoiceDetail } from "./types";

const field = "mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm";
type Line = { key: string; description: string; quantity: string; unit_price: string };
const initialLine: Line = { key: "new", description: "", quantity: "1", unit_price: "" };

export function InvoiceForm({ orgId, invoice, defaultDate, createKey, currency }: {
  orgId: string; invoice?: InvoiceDetail; defaultDate: string; createKey: string; currency: string;
}) {
  const [state, action, pending] = useActionState(
    saveDraft.bind(null, orgId, invoice?.id ?? null, createKey), {} as FormState,
  );
  const [name, setName] = useState(invoice?.customer_name ?? "");
  const [email, setEmail] = useState(invoice?.customer_email ?? "");
  const [due, setDue] = useState(invoice?.due_on ?? defaultDate);
  const [notes, setNotes] = useState(invoice?.notes ?? "");
  const [lines, setLines] = useState<Line[]>(invoice?.items.map((item) => ({
    key: item.id, description: item.description, quantity: item.quantity, unit_price: item.unit_price,
  })) ?? [initialLine]);

  function changeLine(key: string, changes: Partial<Omit<Line, "key">>) {
    setLines((current) => current.map((line) => line.key === key ? { ...line, ...changes } : line));
  }

  return (
    <form action={action} className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5">
      <input name="items" type="hidden" value={JSON.stringify(lines.map(({ description, quantity, unit_price }) => (
        { description, quantity, unit_price }
      )))} />
      <div className="grid gap-3 text-sm sm:grid-cols-3">
        <label>Customer name<input className={field} name="customer_name" value={name}
          onChange={(event) => setName(event.target.value)} required maxLength={150} /></label>
        <label>Customer email (optional)<input className={field} type="email" name="customer_email" value={email}
          onChange={(event) => setEmail(event.target.value)} maxLength={254} /></label>
        <label>Due date<input className={field} type="date" name="due_on" value={due}
          onChange={(event) => setDue(event.target.value)} required /></label>
      </div>

      <fieldset className="space-y-3">
        <legend className="mb-2 font-semibold">Line items</legend>
        {lines.map((line, index) => (
          <fieldset key={line.key} className="grid gap-3 rounded-xl border border-slate-200 p-3 text-sm sm:grid-cols-[2fr_1fr_1fr_auto]">
            <legend className="px-1 text-slate-600">Line {index + 1}</legend>
            <label>Description<input className={field} value={line.description} required maxLength={300}
              onChange={(event) => changeLine(line.key, { description: event.target.value })} /></label>
            <label>Quantity<input className={field} value={line.quantity} required inputMode="decimal"
              pattern="[0-9]{1,9}([.][0-9]{1,3})?" title="Up to three decimal places"
              onChange={(event) => changeLine(line.key, { quantity: event.target.value })} /></label>
            <label>Unit price ({currency})<input className={field} value={line.unit_price} required inputMode="decimal"
              pattern="[0-9]{1,16}([.][0-9]{1,2})?" title="Up to two decimal places"
              onChange={(event) => changeLine(line.key, { unit_price: event.target.value })} /></label>
            {lines.length > 1 && <button type="button" aria-label={`Remove line ${index + 1}`}
              onClick={() => setLines((current) => current.filter((item) => item.key !== line.key))}
              className="self-end justify-self-start px-1 py-2 text-red-800 underline">Remove</button>}
          </fieldset>
        ))}
        <button type="button" disabled={lines.length >= 100} onClick={() =>
          setLines((current) => [...current, { ...initialLine, key: crypto.randomUUID() }])
        } className="rounded-lg border border-teal-700 px-3 py-2 text-sm font-medium text-teal-800 disabled:opacity-50">
          Add line
        </button>
      </fieldset>

      <label className="block text-sm">Notes (optional)<textarea className={field} name="notes"
        value={notes} rows={3} maxLength={1000} onChange={(event) => setNotes(event.target.value)} /></label>
      {state.error && <p role="alert" className="text-sm text-red-700">{state.error}</p>}
      <button disabled={pending} className="rounded-lg bg-teal-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
        {pending ? "Saving..." : "Save draft"}
      </button>
    </form>
  );
}

export function IssueForm({ orgId, invoiceId }: { orgId: string; invoiceId: string }) {
  const [state, action, pending] = useActionState(
    async (_previous: FormState, _form: FormData) => issueInvoice(orgId, invoiceId),
    {} as FormState,
  );
  return (
    <form action={action} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
      <h2 className="font-semibold">Issue invoice</h2>
      <p className="text-sm text-slate-700">Review the saved draft first. Issuing locks the customer details, due date, and line items.</p>
      {state.error && <p role="alert" className="text-sm text-red-700">{state.error}</p>}
      <button disabled={pending} className="rounded-lg bg-teal-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
        {pending ? "Issuing..." : "Issue saved draft"}
      </button>
    </form>
  );
}

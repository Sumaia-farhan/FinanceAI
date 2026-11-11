"use client";

import { useActionState, useState } from "react";
import type { FormState } from "@/features/auth/actions";
import { changeInvoicePayment } from "./actions";
import { formatMoney } from "@/features/dashboard/format";
import type { InvoiceDetail } from "./types";

const field = "mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm";

function VoidControl({ orgId, invoiceId, paymentId }: { orgId: string; invoiceId: string; paymentId?: string }) {
  const [state, action, pending] = useActionState(changeInvoicePayment.bind(
    null, orgId, invoiceId, paymentId ?? null, paymentId ? "void-payment" : "void", "",
  ), {} as FormState);
  return (
    <details className="mt-2 text-sm">
      <summary className="w-fit cursor-pointer text-red-800">{paymentId ? "Void payment" : "Void invoice"}</summary>
      <form action={action} className="mt-2 grid gap-2">
        <label>Reason<input className={field} name="reason" required maxLength={300} /></label>
        {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
        <button className="w-fit rounded border border-red-300 px-3 py-2 text-red-800" disabled={pending}>
          {pending ? "Voiding..." : "Confirm void"}
        </button>
      </form>
    </details>
  );
}

export function InvoicePayments({ orgId, invoice, today, canWrite, createKey }: {
  orgId: string; invoice: InvoiceDetail; today: string; canWrite: boolean; createKey: string;
}) {
  const [amount, setAmount] = useState("");
  const [date, setDate] = useState(today);
  const [reference, setReference] = useState("");
  const [state, action, pending] = useActionState(changeInvoicePayment.bind(
    null, orgId, invoice.id, null, "pay", createKey,
  ), {} as FormState);
  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5">
      <h2 className="font-semibold">Payments</h2>
      <dl className="flex flex-wrap gap-5 text-sm">
        <div><dt>Paid</dt><dd className="font-medium">{formatMoney(invoice.paid, invoice.currency)}</dd></div>
        <div><dt>Outstanding</dt><dd className="font-medium">{formatMoney(invoice.outstanding, invoice.currency)}</dd></div>
      </dl>
      {invoice.payments.length ? <ul className="divide-y divide-slate-200 text-sm">
        {invoice.payments.map((payment) => (
          <li className="py-3" key={payment.id}>
            <p className="flex flex-wrap gap-3">
              <strong>{formatMoney(payment.amount, invoice.currency)}</strong>
              <span>{payment.paid_on}</span><span>{payment.status === "void" ? "Voided" : "Recorded"}</span>
              {payment.reference && <span>{payment.reference}</span>}
            </p>
            {canWrite && payment.status === "posted" && <VoidControl orgId={orgId} invoiceId={invoice.id} paymentId={payment.id} />}
          </li>
        ))}
      </ul> : <p className="text-sm text-slate-600">No payments recorded.</p>}

      {canWrite && invoice.status === "issued" && invoice.outstanding !== "0.00" && (
        <form action={action} className="space-y-3 border-t border-slate-200 pt-4">
          <div className="grid gap-3 text-sm sm:grid-cols-3">
            <label>Amount<input className={field} name="amount" inputMode="decimal" value={amount}
              onChange={(event) => setAmount(event.target.value)} required maxLength={19} /></label>
            <label>Payment date<input className={field} type="date" name="paid_on" value={date}
              onChange={(event) => setDate(event.target.value)} required min={invoice.issued_on ?? undefined} max={today} /></label>
            <label>Reference (optional)<input className={field} name="reference" value={reference}
              onChange={(event) => setReference(event.target.value)} maxLength={150} /></label>
          </div>
          {state.error && <p role="alert" className="text-sm text-red-700">{state.error}</p>}
          <button disabled={pending} className="rounded-lg bg-teal-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
            {pending ? "Recording..." : "Record payment"}
          </button>
        </form>
      )}
      {canWrite && invoice.status !== "void" && invoice.paid === "0.00" &&
        <VoidControl orgId={orgId} invoiceId={invoice.id} />}
    </section>
  );
}

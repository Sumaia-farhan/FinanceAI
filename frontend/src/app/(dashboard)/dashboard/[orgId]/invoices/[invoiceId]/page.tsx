import Link from "next/link";
import { formatMoney } from "@/features/dashboard/format";
import { InvoiceForm, IssueForm } from "@/features/invoices/forms";
import { InvoicePayments } from "@/features/invoices/payments";
import { workspaceDay } from "@/features/workspace/date";
import { invoiceStatus, type InvoiceDetail } from "@/features/invoices/types";
import type { Workspace } from "@/features/onboarding/types";
import { WorkspaceNav } from "@/features/workspace/nav";
import { financeApi } from "@/lib/finance-api";

export default async function InvoiceDetailPage({ params, searchParams }: {
  params: Promise<{ orgId: string; invoiceId: string }>;
  searchParams: Promise<{ result?: string; edit?: string }>;
}) {
  const [{ orgId, invoiceId }, query] = await Promise.all([params, searchParams]);
  const scope = encodeURIComponent(orgId);
  const organization = `/organizations/${scope}`;
  const base = `/dashboard/${scope}`;
  const path = `${base}/invoices/${encodeURIComponent(invoiceId)}`;
  const [workspace, invoice] = await Promise.all([
    financeApi<Workspace>(organization),
    financeApi<InvoiceDetail>(`${organization}/invoices/${encodeURIComponent(invoiceId)}`),
  ]);
  const canEdit = invoice.status === "draft" && workspace.role !== "viewer";
  const editing = canEdit && query.edit === "true";

  return (
    <main className="min-h-dvh bg-slate-50 text-slate-900">
      <WorkspaceNav base={base} current="invoices" />
      <div className="mx-auto max-w-5xl space-y-5 px-5 py-8 sm:px-8">
        <Link href={`${base}/invoices`} className="text-sm text-teal-800 underline">Back to invoices</Link>
        <header className="flex items-center justify-between gap-3">
          <div><p className="text-sm text-slate-600">{invoiceStatus(invoice)}</p>
            <h1 className="mt-1 text-3xl font-semibold tracking-tight">{invoice.invoice_no}</h1></div>
          {canEdit && <Link href={editing ? path : `${path}?edit=true`} className="text-sm text-teal-800 underline">
            {editing ? "Cancel editing" : "Edit draft"}
          </Link>}
        </header>
        {query.result === "saved" && <p role="status" className="text-sm text-teal-800">Draft saved.</p>}
        {query.result === "issued" && <p role="status" className="text-sm text-teal-800">Invoice issued.</p>}
        {query.result === "pay" && <p role="status" className="text-sm text-teal-800">Payment recorded.</p>}
        {query.result === "void-payment" && <p role="status" className="text-sm text-teal-800">Payment voided.</p>}
        {query.result === "void" && <p role="status" className="text-sm text-teal-800">Invoice voided.</p>}

        {editing ? <InvoiceForm key={invoice.id} invoice={invoice} orgId={orgId} createKey=""
          currency={invoice.currency} defaultDate={invoice.due_on} /> : (
          <>
            <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5">
              <dl className="grid gap-4 text-sm sm:grid-cols-3">
                <div><dt className="text-slate-600">Customer</dt><dd className="font-medium">{invoice.customer_name}</dd>
                  {invoice.customer_email && <dd className="break-all">{invoice.customer_email}</dd>}</div>
                <div><dt className="text-slate-600">Due date</dt><dd>{invoice.due_on}</dd></div>
                {invoice.issued_on && <div><dt className="text-slate-600">Issue date</dt><dd>{invoice.issued_on}</dd></div>}
              </dl>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm tabular-nums">
                  <thead className="border-b border-slate-200"><tr>
                    <th scope="col" className="py-2">Description</th>
                    <th scope="col" className="px-3 py-2 text-right">Quantity</th>
                    <th scope="col" className="px-3 py-2 text-right">Unit price</th>
                    <th scope="col" className="py-2 text-right">Line total</th>
                  </tr></thead>
                  <tbody>{invoice.items.map((line) => (
                    <tr key={line.id} className="border-b border-slate-100">
                      <th scope="row" className="py-3 text-left font-normal">{line.description}</th>
                      <td className="px-3 py-3 text-right">{line.quantity}</td>
                      <td className="whitespace-nowrap px-3 py-3 text-right">{formatMoney(line.unit_price, invoice.currency)}</td>
                      <td className="whitespace-nowrap py-3 text-right">{formatMoney(line.line_total, invoice.currency)}</td>
                    </tr>
                  ))}</tbody>
                  <tfoot><tr><th scope="row" colSpan={3} className="py-3 text-right">Total</th>
                    <td className="whitespace-nowrap py-3 pl-3 text-right font-semibold">{formatMoney(invoice.total, invoice.currency)}</td>
                  </tr></tfoot>
                </table>
              </div>
              {invoice.notes && <div className="text-sm"><h2 className="font-semibold">Notes</h2>
                <p className="whitespace-pre-wrap text-slate-700">{invoice.notes}</p></div>}
            </section>
            {canEdit && <IssueForm orgId={orgId} invoiceId={invoiceId} />}
            <InvoicePayments key={query.result ?? invoice.id} orgId={orgId} invoice={invoice}
              today={workspaceDay(workspace.timezone)} canWrite={workspace.role !== "viewer"}
              createKey={crypto.randomUUID()} />
          </>
        )}
      </div>
    </main>
  );
}

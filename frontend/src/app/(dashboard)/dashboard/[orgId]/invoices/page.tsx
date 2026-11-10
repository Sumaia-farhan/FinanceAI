import Link from "next/link";
import { formatMoney } from "@/features/dashboard/format";
import { invoiceStatus, type InvoicePage } from "@/features/invoices/types";
import type { Workspace } from "@/features/onboarding/types";
import { WorkspaceNav } from "@/features/workspace/nav";
import { financeApi, financeEnvelope } from "@/lib/finance-api";

export default async function InvoicesPage({ params, searchParams }: {
  params: Promise<{ orgId: string }>;
  searchParams: Promise<{ q?: string; status?: string; overdue?: string; page?: string }>;
}) {
  const [{ orgId }, query] = await Promise.all([params, searchParams]);
  const base = `/dashboard/${encodeURIComponent(orgId)}`;
  const path = `${base}/invoices`;
  const organization = `/organizations/${encodeURIComponent(orgId)}`;
  const filters = new URLSearchParams();
  if (typeof query.q === "string" && query.q.trim()) filters.set("q", query.q.trim().slice(0, 150));
  if (query.status === "draft" || query.status === "issued" || query.status === "void") filters.set("status", query.status);
  if (query.overdue === "true") filters.set("overdue", "true");
  if (typeof query.page === "string" && /^[1-9]\d{0,5}$/.test(query.page)) filters.set("page", query.page);
  const [workspace, invoices] = await Promise.all([
    financeApi<Workspace>(organization),
    financeEnvelope<InvoicePage>(`${organization}/invoices?${filters}`),
  ]);
  const { page, limit, total } = invoices.meta;
  const pages = Math.max(1, Math.ceil(total / limit));
  function pageHref(number: number) {
    const next = new URLSearchParams(filters);
    next.set("page", String(number));
    return `${path}?${next}`;
  }

  return (
    <main className="min-h-dvh bg-slate-50 text-slate-900">
      <WorkspaceNav base={base} current="invoices" />
      <div className="mx-auto max-w-7xl space-y-5 px-5 py-8 sm:px-8">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div><p className="text-sm text-slate-600">{workspace.name}</p>
            <h1 className="mt-1 text-3xl font-semibold tracking-tight">Invoices</h1></div>
          {workspace.role !== "viewer" &&
            <Link href={`${path}/new`} className="rounded-lg bg-teal-800 px-4 py-2 text-sm font-semibold text-white">New invoice</Link>}
        </header>
        <form method="get" action={path} className="flex flex-wrap items-end gap-3 rounded-2xl border border-slate-200 bg-white p-4 text-sm">
          <label>Search<input name="q" defaultValue={filters.get("q") ?? ""} maxLength={150}
            placeholder="Invoice number or customer" className="mt-1 block rounded-lg border border-slate-300 px-3 py-2" /></label>
          <label>Status<select name="status" defaultValue={filters.get("status") ?? ""}
            className="mt-1 block rounded-lg border border-slate-300 bg-white px-3 py-2">
            <option value="">All statuses</option><option value="draft">Draft</option>
            <option value="issued">Issued</option><option value="void">Voided</option>
          </select></label>
          <label className="flex items-center gap-2 py-2">
            <input name="overdue" type="checkbox" value="true" defaultChecked={filters.has("overdue")} /> Overdue only
          </label>
          <button className="rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white">Apply filters</button>
          <Link href={path} className="py-2 underline">Reset</Link>
        </form>

        <section aria-label="Invoice records" className="rounded-2xl border border-slate-200 bg-white">
          {invoices.data.length ? <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-100 text-slate-700"><tr>
                {["Invoice", "Customer", "Due", "Status", "Total"].map((name) =>
                  <th key={name} scope="col" className={`px-4 py-3 ${name === "Total" ? "text-right" : ""}`}>{name}</th>)}
              </tr></thead>
              <tbody>{invoices.data.map((invoice) => (
                <tr key={invoice.id} className="border-t border-slate-200">
                  <th scope="row" className="whitespace-nowrap px-4 py-3 font-medium">
                    <Link href={`${path}/${invoice.id}`} className="text-teal-800 underline">{invoice.invoice_no}</Link>
                  </th>
                  <td className="px-4 py-3">{invoice.customer_name}</td>
                  <td className="whitespace-nowrap px-4 py-3">{invoice.due_on}</td>
                  <td className="px-4 py-3">{invoiceStatus(invoice)}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums">{formatMoney(invoice.total, invoice.currency)}</td>
                </tr>
              ))}</tbody>
            </table>
          </div> : <p className="p-5 text-sm text-slate-600">No invoices match these filters.</p>}
          {(pages > 1 || page > 1) && (
            <nav aria-label="Invoice pages" className="flex justify-between gap-2 border-t border-slate-200 p-4 text-sm">
              <span>Page {page} of {pages} · {total} invoices</span>
              <div className="flex gap-4">
                {page > 1 && <Link className="underline" href={pageHref(Math.min(page - 1, pages))}>Previous</Link>}
                {page < pages && <Link className="underline" href={pageHref(page + 1)}>Next</Link>}
              </div>
            </nav>
          )}
        </section>
      </div>
    </main>
  );
}

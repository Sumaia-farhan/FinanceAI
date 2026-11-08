import Link from "next/link";
import { formatMoney } from "@/features/dashboard/format";
import { transactionFilters } from "@/features/transactions/filters";
import { TransactionForm, VoidForm } from "@/features/transactions/forms";
import type { Transaction, TransactionPage } from "@/features/transactions/types";
import type { Workspace } from "@/features/onboarding/types";
import type { Category } from "@/features/workspace/categories";
import { workspaceDay } from "@/features/workspace/date";
import { WorkspaceNav } from "@/features/workspace/nav";
import { financeApi, financeEnvelope, FinanceApiError } from "@/lib/finance-api";

const control = "mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm";
const uuid = /^[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-[\da-f]{4}-[\da-f]{12}$/i;
const resultMessages: Record<string, string> = {
  created: "Transaction added.", updated: "Transaction updated.", voided: "Transaction voided.",
};

export default async function TransactionsPage({ params, searchParams }: {
  params: Promise<{ orgId: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const [{ orgId }, query] = await Promise.all([params, searchParams]);
  const organization = `/organizations/${encodeURIComponent(orgId)}`;
  const base = `/dashboard/${encodeURIComponent(orgId)}`;
  const path = `${base}/transactions`;
  const raw = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (typeof value === "string") raw.set(key, value);
  }
  const filters = transactionFilters(raw, true);
  const [workspace, categories] = await Promise.all([
    financeApi<Workspace>(organization),
    financeApi<Category[]>(`${organization}/categories?include_archived=true`),
  ]);
  const canWrite = workspace.role !== "viewer";
  const edit = raw.get("edit");
  let result: TransactionPage | undefined;
  let errorMessage = "";
  let transaction: Transaction | undefined;

  try {
    result = await financeEnvelope<TransactionPage>(`${organization}/transactions?${filters}`);
  } catch (error) {
    if (!(error instanceof FinanceApiError)) throw error;
    errorMessage = error.message;
  }
  if (canWrite && edit && uuid.test(edit)) {
    try {
      transaction = await financeApi<Transaction>(`${organization}/transactions/${edit}`);
    } catch (error) {
      if (!(error instanceof FinanceApiError)) throw error;
      errorMessage = error.message;
    }
  }

  const categoryNames = new Map(categories.map((category) => [category.id, category.name]));
  const exportFilters = transactionFilters(filters, false);
  const page = result?.meta.page ?? 1;
  const limit = result?.meta.limit ?? 25;
  const total = result?.meta.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / limit));
  const notice = resultMessages[raw.get("result") ?? ""];

  function listHref(overrides: Record<string, string> = {}) {
    const next = new URLSearchParams(filters);
    for (const [key, value] of Object.entries(overrides)) next.set(key, value);
    return `${path}?${next}`;
  }

  return (
    <main className="min-h-dvh bg-slate-50 text-slate-900">
      <WorkspaceNav base={base} current="transactions" />
      <div className="mx-auto max-w-7xl space-y-5 px-5 py-8 sm:px-8">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div><p className="text-sm text-slate-600">{workspace.name}</p>
            <h1 className="mt-1 text-3xl font-semibold tracking-tight">Transactions</h1></div>
          <a href={`${path}/export?${exportFilters}`} className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold">
            Export CSV
          </a>
        </header>
        {notice && <p role="status" className="text-sm text-teal-800">{notice}</p>}
        <form method="get" action={path} className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 text-sm sm:grid-cols-3">
          <label>Search<input name="q" className={control} defaultValue={filters.get("q") ?? ""}
            placeholder="Description or merchant" maxLength={150} /></label>
          <label>Type<select name="type" className={control} defaultValue={filters.get("type") ?? ""}>
            <option value="">All types</option><option value="income">Income</option><option value="expense">Expense</option>
          </select></label>
          <label>Category<select name="category_id" className={control} defaultValue={filters.get("category_id") ?? ""}>
            <option value="">All categories</option>
            {categories.map((item) => <option key={item.id} value={item.id}>{item.name} ({item.type})</option>)}
          </select></label>
          <label>From<input type="date" name="from" className={control} defaultValue={filters.get("from") ?? ""} /></label>
          <label>To<input type="date" name="to" className={control} defaultValue={filters.get("to") ?? ""} /></label>
          <label>Status<select name="status" className={control} defaultValue={filters.get("status") ?? "posted"}>
            <option value="posted">Posted</option><option value="void">Voided</option><option value="all">All statuses</option>
          </select></label>
          <div className="flex items-center gap-3 sm:col-span-3">
            <button className="rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white">Apply filters</button>
            <Link href={path} className="underline">Reset</Link>
          </div>
        </form>
        {errorMessage && <p role="alert" className="text-sm text-red-700">{errorMessage}</p>}

        <div className={canWrite ? "grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_20rem]" : ""}>
          <section aria-label="Transaction records" className="min-w-0 rounded-2xl border border-slate-200 bg-white">
            {result && result.data.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-100 text-slate-700"><tr>
                    {["Date", "Description", "Category", "Amount", "Status"].map((label) =>
                      <th key={label} scope="col" className="px-4 py-3">{label}</th>)}
                    {canWrite && <th scope="col" className="px-4 py-3">Actions</th>}
                  </tr></thead>
                  <tbody>{result.data.map((item) => (
                    <tr key={item.id} className="border-t border-slate-200">
                      <td className="whitespace-nowrap px-4 py-3">{item.occurred_on}</td>
                      <th scope="row" className="min-w-40 px-4 py-3 font-medium">
                        {item.description}
                        {item.merchant && <span className="block text-xs font-normal text-slate-600">{item.merchant}</span>}
                      </th>
                      <td className="px-4 py-3">{categoryNames.get(item.category_id ?? "") ?? "Uncategorized"}</td>
                      <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums">
                        {formatMoney(item.type === "expense" ? `-${item.amount}` : item.amount, item.currency)}
                      </td>
                      <td className="px-4 py-3">{item.status === "void" ? "Voided" : "Posted"}</td>
                      {canWrite && <td className="px-4 py-3">{item.status === "posted" && item.source === "manual" &&
                        <Link className="text-teal-800 underline" href={listHref({ edit: item.id })}>Edit</Link>}</td>}
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            ) : (
              <p className="p-5 text-sm text-slate-600">{result ? "No transactions match these filters." : "Transactions could not be loaded."}</p>
            )}
            {result && (pages > 1 || page > 1) && (
              <nav aria-label="Transaction pages" className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-200 p-4 text-sm">
                <span>Page {page} of {pages} · {total} records</span>
                <div className="flex gap-4">
                  {page > 1 && <Link className="underline" href={listHref({ page: String(Math.min(page - 1, pages)) })}>Previous</Link>}
                  {page < pages && <Link className="underline" href={listHref({ page: String(page + 1) })}>Next</Link>}
                </div>
              </nav>
            )}
          </section>

          {canWrite && (
            <section className="rounded-2xl border border-slate-200 bg-white p-5">
              <div className="mb-4 flex items-center justify-between gap-2">
                <h2 className="font-semibold">{transaction ? "Edit transaction" : "New transaction"}</h2>
                {transaction && <Link className="text-sm underline" href={listHref()}>Cancel</Link>}
              </div>
              {!transaction || (transaction.source === "manual" && transaction.status === "posted") ? (
                <TransactionForm key={transaction?.id ?? "new"} orgId={orgId} keyValue={crypto.randomUUID()}
                  query={filters.toString()} categories={categories} transaction={transaction}
                  defaultDate={workspaceDay(workspace.timezone)} />
              ) : <p className="text-sm">Only posted manual transactions can be edited here.</p>}
              {transaction?.source === "manual" && transaction.status === "posted" &&
                <VoidForm key={transaction.id} orgId={orgId} txId={transaction.id} query={filters.toString()} />}
            </section>
          )}
        </div>
      </div>
    </main>
  );
}

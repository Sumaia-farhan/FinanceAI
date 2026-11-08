import Link from "next/link";
import { BudgetForm } from "@/features/budgets/form";
import { thresholdLabels, type Budget } from "@/features/budgets/types";
import { formatMoney } from "@/features/dashboard/format";
import type { Workspace } from "@/features/onboarding/types";
import type { Category } from "@/features/workspace/categories";
import { workspaceDay } from "@/features/workspace/date";
import { WorkspaceNav } from "@/features/workspace/nav";
import { financeApi } from "@/lib/finance-api";

const colors = {
  on_track: "bg-teal-700",
  warning: "bg-amber-600",
  reached: "bg-red-700",
};

export default async function BudgetsPage({ params, searchParams }: {
  params: Promise<{ orgId: string }>;
  searchParams: Promise<{ month?: string; edit?: string; result?: string }>;
}) {
  const [{ orgId }, query] = await Promise.all([params, searchParams]);
  const base = `/dashboard/${encodeURIComponent(orgId)}`;
  const path = `${base}/budgets`;
  const organization = `/organizations/${encodeURIComponent(orgId)}`;
  const workspace = await financeApi<Workspace>(organization);
  const selected = typeof query.month === "string" && /^[1-9]\d{3}-(0[1-9]|1[0-2])$/.test(query.month)
    ? query.month : workspaceDay(workspace.timezone).slice(0, 7);
  const month = `${selected}-01`;
  const [budgets, categories] = await Promise.all([
    financeApi<Budget[]>(`${organization}/budgets?month=${month}`),
    financeApi<Category[]>(`${organization}/categories?type=expense`),
  ]);
  const canWrite = workspace.role !== "viewer";
  const editing = canWrite ? budgets.find((budget) => budget.id === query.edit) : undefined;
  const used = new Set(budgets.map((budget) => budget.category_id));
  const choices = categories.filter((category) => !used.has(category.id));
  const monthLabel = new Intl.DateTimeFormat("en", { month: "long", year: "numeric", timeZone: "UTC" })
    .format(new Date(`${month}T00:00:00Z`));

  return (
    <main className="min-h-dvh bg-slate-50 text-slate-900">
      <WorkspaceNav base={base} current="budgets" />
      <div className="mx-auto max-w-7xl space-y-5 px-5 py-8 sm:px-8">
        <header><p className="text-sm text-slate-600">{workspace.name}</p>
          <h1 className="mt-1 text-3xl font-semibold tracking-tight">Monthly budgets</h1></header>
        {(query.result === "saved" || query.result === "removed") && (
          <p role="status" className="text-sm text-teal-800">{query.result === "saved" ? "Budget saved." : "Budget removed."}</p>
        )}
        <form method="get" action={path} className="flex flex-wrap items-end gap-3 text-sm">
          <label>Month<input className="mt-1 block rounded-lg border border-slate-300 bg-white px-3 py-2"
            type="month" name="month" defaultValue={selected} min="1000-01" max="9999-12" required /></label>
          <button className="rounded-lg bg-teal-800 px-4 py-2 font-semibold text-white">View month</button>
        </form>
        <div className={canWrite ? "grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_20rem]" : ""}>
          <section className="rounded-2xl border border-slate-200 bg-white p-5">
            <h2 className="font-semibold">{monthLabel}</h2>
            {budgets.length === 0 ? <p className="mt-4 text-sm text-slate-600">No budgets for this month.</p> : (
              <ul className="mt-3 divide-y divide-slate-200">
                {budgets.map((budget) => (
                  <li key={budget.id} className="space-y-2 py-4">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
                      <h3 className="font-semibold">{budget.category_name}</h3>
                      <span>{thresholdLabels[budget.threshold]} · {budget.usage_percent}%</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
                      <div className={`h-full rounded-full ${colors[budget.threshold]}`}
                        style={{ width: `${Math.min(100, Number(budget.usage_percent))}%` }} />
                    </div>
                    <dl className="flex flex-wrap gap-x-5 gap-y-2 text-sm tabular-nums">
                      <div><dt className="text-slate-600">Spent</dt><dd>{formatMoney(budget.spent, budget.currency)}</dd></div>
                      <div><dt className="text-slate-600">Limit</dt><dd>{formatMoney(budget.limit_amount, budget.currency)}</dd></div>
                      <div><dt className="text-slate-600">Remaining</dt><dd>{formatMoney(budget.remaining, budget.currency)}</dd></div>
                    </dl>
                    {canWrite && <Link className="text-sm text-teal-800 underline" href={`${path}?month=${selected}&edit=${budget.id}`}>Edit budget</Link>}
                  </li>
                ))}
              </ul>
            )}
          </section>
          {canWrite && (
            <section className="rounded-2xl border border-slate-200 bg-white p-5">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="font-semibold">{editing ? "Edit budget" : "New budget"}</h2>
                {editing && <Link className="text-sm underline" href={`${path}?month=${selected}`}>Cancel</Link>}
              </div>
              <BudgetForm key={`${month}:${editing?.id ?? "new"}`} orgId={orgId} month={month} categories={choices} existing={editing} />
            </section>
          )}
        </div>
      </div>
    </main>
  );
}

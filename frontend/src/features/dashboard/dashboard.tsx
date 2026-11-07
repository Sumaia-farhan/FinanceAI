import Link from "next/link";
import { formatMoney } from "./format";
import { MonthlyChart } from "./monthly-chart";
import type { DashboardAnalytics } from "./types";

const dateInput = "mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm";

export function FinanceDashboard({
  workspaceName, path, analytics, invalidRange,
}: {
  workspaceName: string;
  path: string;
  analytics: DashboardAnalytics;
  invalidRange: boolean;
}) {
  const { summary, trends, categories } = analytics;
  const metrics = [
    { label: "Income", amount: summary.income },
    { label: "Expenses", amount: summary.expenses },
    { label: "Net cash flow", amount: summary.net_cash },
    { label: "Closing cash", amount: summary.closing_cash },
  ];
  const highestExpense = Number(categories[0]?.amount ?? 0);

  return (
    <main className="min-h-dvh bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-4 sm:px-8">
          <Link href="/" className="font-semibold tracking-tight">FinanceAI</Link>
          <Link className="text-sm font-medium text-teal-800 underline-offset-4 hover:underline" href="/onboarding">
            Switch workspace
          </Link>
        </div>
      </header>

      <div className="mx-auto max-w-7xl space-y-6 px-5 py-8 sm:px-8 sm:py-10">
        <div>
          <p className="mb-1 text-sm text-slate-600">{workspaceName}</p>
          <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Financial dashboard</h1>
        </div>

        <form action={path} method="get"
          className="grid items-end gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:flex sm:flex-wrap">
          <label className="text-sm font-medium">From
            <input type="date" name="from" className={dateInput} defaultValue={summary.from_date} required />
          </label>
          <label className="text-sm font-medium">To
            <input type="date" name="to" className={dateInput} defaultValue={summary.to_date} required />
          </label>
          <button className="rounded-lg bg-teal-800 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-900">
            Apply dates
          </button>
          <Link href={path} className="px-2 py-2 text-sm text-slate-700 underline underline-offset-4">
            This month
          </Link>
          {invalidRange && (
            <p role="alert" className="w-full text-sm text-red-700">
              Choose valid start and end dates within a 366-day period. Showing this month.
            </p>
          )}
        </form>

        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {metrics.map(({ label, amount }) => (
            <div key={label} className="min-w-0 rounded-2xl border border-slate-200 bg-white p-5">
              <dt className="text-sm text-slate-600">{label}</dt>
              <dd className="mt-2 break-words text-xl font-semibold tracking-tight tabular-nums xl:text-2xl">
                {amount !== null ? formatMoney(amount, summary.currency) : "Unavailable"}
              </dd>
            </div>
          ))}
        </dl>

        <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
          <MonthlyChart points={trends} currency={summary.currency} />
          <section className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
            <h2 className="text-lg font-semibold">Expenses by category</h2>
            {categories.length === 0 ? (
              <p className="mt-4 text-sm text-slate-600">No posted expenses in this date range.</p>
            ) : (
              <ul className="mt-5 space-y-4">
                {categories.map((category) => (
                  <li key={category.category_id ?? "uncategorized"}>
                    <div className="flex flex-wrap justify-between gap-x-2 gap-y-1 text-sm">
                      <span>{category.name}</span>
                      <span className="font-medium tabular-nums">{formatMoney(category.amount, summary.currency)}</span>
                    </div>
                    <div className="mt-2 h-2 overflow-hidden rounded-full bg-indigo-50" aria-hidden="true">
                      <div className="h-full rounded-full bg-indigo-400"
                        style={{ width: `${100 * (Number(category.amount) / highestExpense)}%` }} />
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}

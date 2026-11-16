import Link from "next/link";
import { formatMoney } from "@/features/dashboard/format";
import { MonthlyChart } from "@/features/dashboard/monthly-chart";
import type { ReportDetail } from "@/features/reports/types";
import { WorkspaceNav } from "@/features/workspace/nav";
import { financeApi } from "@/lib/finance-api";

export default async function ReportPage({ params }: { params: Promise<{ orgId: string; reportId: string }> }) {
  const { orgId, reportId } = await params;
  const id = encodeURIComponent(orgId);
  const report = await financeApi<ReportDetail>(`/organizations/${id}/reports/${encodeURIComponent(reportId)}`);
  const base = `/dashboard/${id}`;
  const { summary, trends, categories } = report.metrics;
  const rows = [
    ["Income", summary.income], ["Expenses", summary.expenses], ["Net cash flow", summary.net_cash],
    ["Closing cash", summary.closing_cash], ["Invoice outstanding", summary.outstanding],
  ] as const;
  return (
    <main className="min-h-dvh bg-slate-50 text-slate-900">
      <WorkspaceNav base={base} current="reports" />
      <div className="mx-auto max-w-5xl space-y-5 px-5 py-8 sm:px-8">
        <Link href={`${base}/reports`} className="text-sm text-teal-800 underline">Back to reports</Link>
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div><p className="text-sm text-slate-600">{report.from_date} to {report.to_date}</p>
            <h1 className="mt-1 text-3xl font-semibold tracking-tight">Saved report</h1></div>
          <a className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold"
            href={`${base}/reports/${report.id}/export`}>Export CSV</a>
        </header>
        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {rows.map(([label, value]) => <div key={label} className="rounded-xl border border-slate-200 bg-white p-4">
            <dt className="text-sm text-slate-600">{label}</dt>
            <dd className="mt-1 break-words font-semibold tabular-nums">{value === null ? "Unavailable" : formatMoney(value, summary.currency)}</dd>
          </div>)}
        </dl>
        <MonthlyChart points={trends} currency={summary.currency} />
        <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold">Expenses by category</h2>
          {!categories.length && <p className="mt-3 text-sm text-slate-600">No posted expenses in this period.</p>}
          <dl className="mt-2 divide-y divide-slate-200">
            {categories.map((category) => <div className="flex justify-between gap-3 py-2 text-sm" key={category.category_id ?? "none"}>
              <dt>{category.name}</dt><dd>{formatMoney(category.amount, summary.currency)}</dd>
            </div>)}
          </dl>
        </section>
      </div>
    </main>
  );
}

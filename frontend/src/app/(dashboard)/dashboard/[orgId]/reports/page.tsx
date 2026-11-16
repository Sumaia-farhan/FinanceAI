import Link from "next/link";
import type { Workspace } from "@/features/onboarding/types";
import { ReportForm } from "@/features/reports/form";
import type { ReportPage } from "@/features/reports/types";
import { workspaceDay } from "@/features/workspace/date";
import { WorkspaceNav } from "@/features/workspace/nav";
import { financeApi, financeEnvelope } from "@/lib/finance-api";

export default async function ReportsPage({ params, searchParams }: {
  params: Promise<{ orgId: string }>;
  searchParams: Promise<{ page?: string }>;
}) {
  const [{ orgId }, query] = await Promise.all([params, searchParams]);
  const id = encodeURIComponent(orgId);
  const base = `/dashboard/${id}`;
  const scope = `/organizations/${id}`;
  const page = typeof query.page === "string" && /^[1-9][0-9]{0,5}$/.test(query.page) ? Number(query.page) : 1;
  const [workspace, reports] = await Promise.all([
    financeApi<Workspace>(scope),
    financeEnvelope<ReportPage>(`${scope}/reports?page=${page}`),
  ]);
  const pages = Math.max(1, Math.ceil(reports.meta.total / reports.meta.limit));
  return (
    <main className="min-h-dvh bg-slate-50 text-slate-900">
      <WorkspaceNav base={base} current="reports" />
      <div className="mx-auto max-w-5xl space-y-5 px-5 py-8 sm:px-8">
        <header><p className="text-sm text-slate-600">{workspace.name}</p>
          <h1 className="mt-1 text-3xl font-semibold tracking-tight">Financial reports</h1></header>
        {workspace.role !== "viewer" && <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <ReportForm orgId={orgId} today={workspaceDay(workspace.timezone)} />
        </section>}
        <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold">Saved snapshots</h2>
          {!reports.data.length && <p className="mt-3 text-sm text-slate-600">No saved reports on this page.</p>}
          <ul className="mt-2 divide-y divide-slate-200">
            {reports.data.map((report) => (
              <li key={report.id} className="flex flex-wrap justify-between gap-3 py-3 text-sm">
                <Link className="text-teal-800 underline" href={`${base}/reports/${report.id}`}>
                  {report.from_date} to {report.to_date}
                </Link>
                <span>{report.kind === "monthly" ? "Monthly" : "Custom period"}</span>
              </li>
            ))}
          </ul>
          {(pages > 1 || page > 1) && <nav aria-label="Report pages" className="mt-4 flex gap-4 text-sm">
            {page > 1 && <Link className="underline" href={`${base}/reports?page=${Math.min(page - 1, pages)}`}>Previous</Link>}
            <span>Page {page} of {pages}</span>
            {page < pages && <Link className="underline" href={`${base}/reports?page=${page + 1}`}>Next</Link>}
          </nav>}
        </section>
      </div>
    </main>
  );
}

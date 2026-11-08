import type { Budget } from "@/features/budgets/types";
import { FinanceDashboard } from "@/features/dashboard/dashboard";
import type { DashboardAnalytics } from "@/features/dashboard/types";
import type { Workspace } from "@/features/onboarding/types";
import { financeApi } from "@/lib/finance-api";

type DateQuery = { from?: string | string[]; to?: string | string[] };

function isoDay(value: string | string[] | undefined) {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value) || value.startsWith("0000")) {
    return null;
  }
  const parsed = new Date(`${value}T00:00:00Z`);
  if (!Number.isFinite(parsed.valueOf()) || parsed.toISOString().slice(0, 10) !== value) return null;
  return parsed.valueOf() / 86400000;
}

export default async function DashboardPage({
  params, searchParams,
}: {
  params: Promise<{ orgId: string }>;
  searchParams: Promise<DateQuery>;
}) {
  const [{ orgId }, query] = await Promise.all([params, searchParams]);
  const from = isoDay(query.from);
  const to = isoDay(query.to);
  const hasRange = query.from !== undefined || query.to !== undefined;
  const valid = from !== null && to !== null && to >= from && to - from < 366;
  const suffix = valid ? `?${new URLSearchParams({ from: query.from as string, to: query.to as string })}` : "";
  const path = `/dashboard/${encodeURIComponent(orgId)}`;
  const organization = `/organizations/${encodeURIComponent(orgId)}`;
  const budgetMonth = valid ? `?month=${(query.to as string).slice(0, 7)}-01` : "";
  const [workspace, analytics, budgets] = await Promise.all([
    financeApi<Workspace>(organization),
    financeApi<DashboardAnalytics>(`${organization}/analytics/dashboard${suffix}`),
    financeApi<Budget[]>(`${organization}/budgets${budgetMonth}`),
  ]);

  return (
    <FinanceDashboard workspaceName={workspace.name} path={path}
      analytics={analytics} invalidRange={hasRange && !valid} budgets={budgets} />
  );
}

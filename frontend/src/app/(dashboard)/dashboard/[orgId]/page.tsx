import Link from "next/link";
import type { Workspace } from "@/features/onboarding/types";
import { financeApi } from "@/lib/finance-api";

export default async function DashboardPage({ params }: { params: Promise<{ orgId: string }> }) {
  const { orgId } = await params;
  const workspace = await financeApi<Workspace>(`/organizations/${encodeURIComponent(orgId)}`);

  return (
    <main className="mx-auto max-w-3xl space-y-6 px-6 py-12">
      <Link className="text-sm underline" href="/onboarding">Switch workspace or edit profile</Link>
      <h1 className="text-3xl font-semibold">{workspace.name}</h1>
      <dl className="grid w-fit grid-cols-[auto_auto] gap-x-6 gap-y-2">
        <dt>Role</dt><dd>{workspace.role}</dd>
        <dt>Timezone</dt><dd>{workspace.timezone}</dd>
        <dt>Opening cash</dt><dd>{workspace.currency} {workspace.opening_balance}</dd>
        <dt>Opening date</dt><dd>{workspace.opening_date}</dd>
      </dl>
    </main>
  );
}

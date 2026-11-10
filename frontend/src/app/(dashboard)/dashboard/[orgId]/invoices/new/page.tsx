import Link from "next/link";
import { redirect } from "next/navigation";
import { InvoiceForm } from "@/features/invoices/forms";
import type { Workspace } from "@/features/onboarding/types";
import { workspaceDay } from "@/features/workspace/date";
import { WorkspaceNav } from "@/features/workspace/nav";
import { financeApi } from "@/lib/finance-api";

export default async function NewInvoicePage({ params }: { params: Promise<{ orgId: string }> }) {
  const { orgId } = await params;
  const scope = encodeURIComponent(orgId);
  const base = `/dashboard/${scope}`;
  const workspace = await financeApi<Workspace>(`/organizations/${scope}`);
  if (workspace.role === "viewer") redirect(`${base}/invoices`);

  return (
    <main className="min-h-dvh bg-slate-50 text-slate-900">
      <WorkspaceNav base={base} current="invoices" />
      <div className="mx-auto max-w-5xl space-y-5 px-5 py-8 sm:px-8">
        <Link href={`${base}/invoices`} className="text-sm text-teal-800 underline">Back to invoices</Link>
        <h1 className="text-3xl font-semibold tracking-tight">New invoice draft</h1>
        <InvoiceForm orgId={orgId} defaultDate={workspaceDay(workspace.timezone)}
          currency={workspace.currency} createKey={crypto.randomUUID()} />
      </div>
    </main>
  );
}

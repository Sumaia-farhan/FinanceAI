import Image from "next/image";
import { WorkspaceNav } from "@/features/workspace/nav";
import type { Workspace } from "@/features/onboarding/types";
import type { Category } from "@/features/workspace/categories";
import { ReceiptReview } from "@/features/receipts/review";
import { ReceiptForm } from "@/features/receipts/forms";
import { financeApi } from "@/lib/finance-api";

type Receipt = { id: string; created_at: string; bytes: number; status: string; failure_code: string | null;
  extracted_data: { merchant?: string; date?: string; total?: string; currency?: string } | null };

export default async function ReceiptsPage({ params }: { params: Promise<{ orgId: string }> }) {
  const { orgId } = await params;
  const base = `/dashboard/${encodeURIComponent(orgId)}`;
  const scope = `/organizations/${encodeURIComponent(orgId)}`;
  const [workspace, receipts, categories, ai] = await Promise.all([
    financeApi<Workspace>(scope),
    financeApi<Receipt[]>(`${scope}/receipts`),
    financeApi<Category[]>(`${scope}/categories?type=expense`),
    financeApi<{ enabled: boolean; configured: boolean }>(`${scope}/ai/status`),
  ]);
  return (
    <main className="min-h-dvh bg-slate-50 text-slate-900">
      <WorkspaceNav base={base} current="receipts" />
      <div className="mx-auto max-w-5xl space-y-5 px-5 py-8 sm:px-8">
        <header><p className="text-sm text-slate-600">{workspace.name}</p>
          <h1 className="mt-1 text-3xl font-semibold tracking-tight">Receipts</h1></header>
        {workspace.role !== "viewer" && <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <ReceiptForm orgId={orgId} />
        </section>}
        <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold">Recent uploads</h2>
          {!receipts.length && <p className="mt-3 text-sm text-slate-600">No receipt images uploaded.</p>}
          <ul className="mt-2 divide-y divide-slate-200">
            {receipts.map((receipt) => (
              <li key={receipt.id} className="space-y-3 py-4">
                <p className="text-sm">{new Intl.DateTimeFormat("en", { dateStyle: "medium", timeZone: workspace.timezone })
                  .format(new Date(receipt.created_at))} · {receipt.status === "review" ? "Ready for review" : receipt.status}
                  {" · "}{Math.ceil(receipt.bytes / 1024)} KB</p>
                <details>
                  <summary className="w-fit cursor-pointer text-sm text-teal-800 underline">Preview image</summary>
                  <Image unoptimized src={`${base}/receipts/${receipt.id}/image`} alt="Uploaded receipt"
                    width={640} height={720} className="mt-3 h-auto max-h-160 w-full max-w-lg object-contain" />
                </details>
                {receipt.failure_code && <p className="text-sm text-slate-600">Automatic processing could not finish. You can review manually.</p>}
                {workspace.role !== "viewer" && (receipt.status === "review" || receipt.status === "failed") &&
                  <ReceiptReview key={JSON.stringify(receipt.extracted_data)} orgId={orgId} receiptId={receipt.id}
                    draft={receipt.extracted_data} categories={categories} aiAvailable={ai.enabled && ai.configured} />}
                {receipt.status === "failed" && workspace.role !== "viewer" &&
                  <ReceiptForm orgId={orgId} receiptId={receipt.id} />}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </main>
  );
}

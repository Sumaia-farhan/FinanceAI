import Link from "next/link";
import { archiveThread } from "@/features/assistant/actions";
import type { Workspace } from "@/features/onboarding/types";
import { AssistantForm, CategorySuggestionForm } from "@/features/assistant/form";
import { formatMoney } from "@/features/dashboard/format";
import { WorkspaceNav } from "@/features/workspace/nav";
import { financeApi } from "@/lib/finance-api";

type Thread = { id: string; title: string };
type Evidence = { tool: string; currency: string; from: string; to: string; income?: string;
  expenses?: string; net_cash?: string; closing_cash?: string | null; month?: string;
  budgets?: { category: string; spent: string; limit: string; remaining: string; threshold: string }[] };
type Msg = { id: string; role: string; content: string; evidence: Evidence[] };

export default async function AssistantPage({ params, searchParams }: {
  params: Promise<{ orgId: string }>; searchParams: Promise<{ conversation?: string }>;
}) {
  const [{ orgId }, query] = await Promise.all([params, searchParams]);
  const id = encodeURIComponent(orgId);
  const base = `/dashboard/${id}`;
  const scope = `/organizations/${id}/ai`;
  const [threads, status, workspace] = await Promise.all([
    financeApi<Thread[]>(`${scope}/conversations`),
    financeApi<{ enabled: boolean; configured: boolean }>(`${scope}/status`),
    financeApi<Workspace>(`/organizations/${id}`),
  ]);
  const selected = threads.find((thread) => thread.id === query.conversation);
  const messages = selected ? await financeApi<Msg[]>(`${scope}/conversations/${selected.id}/messages`) : [];
  return <main className="min-h-dvh bg-slate-50 text-slate-900">
    <WorkspaceNav base={base} current="assistant" />
    <div className="mx-auto max-w-6xl space-y-5 px-5 py-8 sm:px-8">
      <h1 className="text-3xl font-semibold">Financial assistant</h1>
      <div className="grid gap-5 lg:grid-cols-[14rem_minmax(0,1fr)]">
        <aside className="h-fit space-y-3 rounded-2xl border border-slate-200 bg-white p-4 text-sm">
          <Link className="font-semibold text-teal-800 underline" href={`${base}/assistant`}>New conversation</Link>
          <ul className="space-y-2">{threads.map((thread) => <li key={thread.id}>
            <Link className={thread.id === selected?.id ? "font-semibold" : "hover:underline"}
              href={`${base}/assistant?conversation=${thread.id}`}>{thread.title}</Link>
          </li>)}</ul>
          {selected && <form action={archiveThread.bind(null, orgId, selected.id)}>
            <button className="text-red-800 underline">Archive conversation</button>
          </form>}
        </aside>
        <div className="space-y-4">
          {messages.map((message) => <article key={message.id} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
            <h2 className="text-sm font-semibold">{message.role === "user" ? "You" : "FinanceAI"}</h2>
            <p className="whitespace-pre-wrap break-words text-sm">{message.content}</p>
            {!!message.evidence.length && <ul aria-label="Verified figures" className="space-y-2 border-t border-slate-200 pt-3 text-sm">
              {message.evidence.map((item) => <li key={item.tool}>
                <Link className="text-teal-800 underline" href={`${base}?from=${encodeURIComponent(item.from)}&to=${encodeURIComponent(item.to)}`}>
                  {item.from} to {item.to}
                </Link>
                <dl className="flex flex-wrap gap-3">
                  {([["Income",item.income],["Expenses",item.expenses],["Net cash flow",item.net_cash],
                    ["Closing cash",item.closing_cash]] as const).filter((entry) => typeof entry[1] === "string")
                    .map(([label, value]) => <div key={label}><dt>{label}</dt>
                      <dd className="font-medium">{formatMoney(value as string, item.currency)}</dd></div>)}
                </dl>
                {!!item.budgets?.length && <ul className="space-y-1">{item.budgets.map((budget) => <li key={budget.category}>
                  {budget.category}: {formatMoney(budget.spent, item.currency)} of {formatMoney(budget.limit, item.currency)}
                </li>)}</ul>}
              </li>)}
            </ul>}
          </article>)}
          {status.enabled && status.configured ? <>
            <AssistantForm orgId={orgId} conversationId={selected?.id ?? null} />
            {workspace.role !== "viewer" && <CategorySuggestionForm orgId={orgId} />}
          </> :
            <p className="rounded-2xl border border-slate-200 bg-white p-5 text-sm">
              Assistant access requires owner consent and a configured approved OpenRouter provider.
            </p>}
        </div>
      </div>
    </div>
  </main>;
}

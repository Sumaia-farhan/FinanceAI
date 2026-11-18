import { AiSettingsForm, InviteForm, MemberForm } from "@/features/access/forms";
import type { Workspace } from "@/features/onboarding/types";
import { WorkspaceNav } from "@/features/workspace/nav";
import { financeApi } from "@/lib/finance-api";

type Member = { id: string; name: string | null; role: string };
type Audit = { id: string; entity_type: string; action: string; created_at: string };

export default async function AccessPage({ params }: { params: Promise<{ orgId: string }> }) {
  const { orgId } = await params;
  const id = encodeURIComponent(orgId);
  const base = `/dashboard/${id}`;
  const scope = `/organizations/${id}`;
  const workspace = await financeApi<Workspace>(scope);
  const owner = workspace.role === "owner";
  const [members, audit, ai] = owner ? await Promise.all([
    financeApi<Member[]>(`${scope}/members`), financeApi<Audit[]>(`${scope}/audit`),
    financeApi<{ enabled: boolean; daily_limit: number; configured: boolean; used: number }>(`${scope}/ai/status`),
  ]) : [[], [], null];

  return <main className="min-h-dvh bg-slate-50 text-slate-900">
    <WorkspaceNav base={base} current="access" />
    <div className="mx-auto max-w-5xl space-y-5 px-5 py-8 sm:px-8">
      <h1 className="text-3xl font-semibold">Workspace access</h1>
      {!owner ? <p>Your workspace role is {workspace.role}. Owners manage members and invitations.</p> : <>
        <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold">Invite a member</h2><InviteForm orgId={orgId} />
        </section>
        <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold">Members</h2>
          <ul className="mt-2 divide-y divide-slate-200">{members.map((member) => (
            <li key={member.id} className="space-y-2 py-3">
              <p className="text-sm font-medium">{member.name || `Member ${member.id.slice(0, 8)}`}</p>
              <MemberForm orgId={orgId} memberId={member.id} role={member.role} />
            </li>
          ))}</ul>
        </section>
        {ai && <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold">OpenRouter processing</h2>
          <AiSettingsForm orgId={orgId} enabled={ai.enabled} limit={ai.daily_limit} configured={ai.configured} used={ai.used} />
        </section>}
        <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold">Recent audit events</h2>
          {audit.length ? <ul className="mt-2 divide-y divide-slate-200">{audit.map((event) => (
            <li key={event.id} className="flex flex-wrap justify-between gap-3 py-2 text-sm">
              <span>{event.action} · {event.entity_type.replaceAll("_", " ")}</span>
              <time dateTime={event.created_at}>{new Intl.DateTimeFormat("en", {
                dateStyle: "medium", timeStyle: "short", timeZone: workspace.timezone,
              }).format(new Date(event.created_at))}</time>
            </li>
          ))}</ul> : <p className="text-sm text-slate-600">No audit events yet.</p>}
        </section>
      </>}
    </div>
  </main>;
}

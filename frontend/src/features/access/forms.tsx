"use client";

import Link from "next/link";
import { useActionState, useSyncExternalStore } from "react";
import { inviteMember, joinWorkspace, updateAiSettings, updateMember, type AccessState } from "./actions";

const input = "mt-1 block rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm";
const button = "rounded-lg bg-teal-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50";

export function InviteForm({ orgId }: { orgId: string }) {
  const [state, action, pending] = useActionState(inviteMember.bind(null, orgId), {} as AccessState);
  return <form action={action} className="space-y-3 text-sm">
    <div className="flex flex-wrap items-end gap-3">
      <label>Email<input className={input} type="email" name="email" maxLength={254} required /></label>
      <label>Role<select className={input} name="role"><option value="member">Member</option><option value="viewer">Viewer</option></select></label>
      <button disabled={pending} className={button}>Create invitation link</button>
    </div>
    {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
    {state.link && <label className="block">Copy this single-use link. It expires in seven days.
      <input readOnly className={`${input} w-full`} value={state.link} onFocus={(event) => event.target.select()} />
    </label>}
  </form>;
}

export function MemberForm({ orgId, memberId, role }: { orgId: string; memberId: string; role: string }) {
  const [state, action, pending] = useActionState(updateMember.bind(null, orgId, memberId), {} as AccessState);
  return <form action={action} className="space-y-2 text-sm">
    <div className="flex flex-wrap items-end gap-2">
      <label>Role<select className={input} name="role" defaultValue={role}>
        <option value="owner">Owner</option><option value="member">Member</option><option value="viewer">Viewer</option>
      </select></label>
      <button name="operation" value="save" className={button} disabled={pending}>Save role</button>
      <button name="operation" value="remove" className="rounded border border-red-300 px-3 py-2 text-red-800"
        disabled={pending} onClick={(event) => {
          if (!window.confirm("Remove this person's access to the workspace?")) event.preventDefault();
        }}>Remove</button>
    </div>
    {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
    {state.success && <p role="status" className="text-teal-800">{state.success}</p>}
  </form>;
}

function subscribe(callback: () => void) {
  window.addEventListener("hashchange", callback);
  return () => window.removeEventListener("hashchange", callback);
}

export function JoinForm({ signedIn }: { signedIn: boolean }) {
  const token = useSyncExternalStore(subscribe,
    () => new URLSearchParams(window.location.hash.slice(1)).get("token") ?? "", () => "");
  const [state, action, pending] = useActionState(joinWorkspace, {} as AccessState);
  if (!signedIn) return <p>Sign in with the invited email address, then reopen this link. <Link className="underline" href="/auth/sign-in">Sign in</Link></p>;
  return <form action={action} className="space-y-4">
    <input type="hidden" name="token" value={token} />
    {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
    <button disabled={!token || pending} className={button}>Accept invitation</button>
  </form>;
}


export function AiSettingsForm({ orgId, enabled, limit, configured, used }: {
  orgId: string; enabled: boolean; limit: number; configured: boolean; used: number;
}) {
  const [state, action, pending] = useActionState(updateAiSettings.bind(null, orgId), {} as AccessState);
  return <form action={action} className="space-y-3 text-sm">
    <p>AI requests send the data needed for each task to OpenRouter. Only enable processing after reviewing your workspace's data policy.</p>
    {!configured && <p>Approved provider credentials still need to be configured.</p>}
    <label className="flex items-center gap-2"><input type="checkbox" name="enabled" defaultChecked={enabled} /> Enable AI for this workspace</label>
    <label>Daily request limit<input className={input} type="number" name="limit" min={0} max={1000} required defaultValue={limit} /></label>
    <p>{used} requests used today.</p>
    {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
    {state.success && <p role="status" className="text-teal-800">{state.success}</p>}
    <button disabled={pending} className={button}>Save AI settings</button>
  </form>;
}

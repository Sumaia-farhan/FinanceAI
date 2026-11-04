"use client";

import { useActionState } from "react";
import type { FormState } from "@/features/auth/actions";
import { createWorkspace, saveProfile } from "./actions";

const input = "mt-1 block w-full rounded border border-slate-400 p-2";
const button = "w-fit rounded bg-slate-900 px-4 py-2 text-white disabled:opacity-50";

export function ProfileForm({ fullName }: { fullName: string }) {
  const [state, action, pending] = useActionState(saveProfile, {} as FormState);
  return (
    <form action={action} className="grid gap-3">
      <label>
        Full name
        <input className={input} name="full_name" defaultValue={fullName} autoComplete="name" required maxLength={100} />
      </label>
      {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
      {state.success && <p role="status">{state.success}</p>}
      <button className={button} disabled={pending}>{pending ? "Saving..." : "Save profile"}</button>
    </form>
  );
}

export function WorkspaceForm() {
  const [state, action, pending] = useActionState(createWorkspace, {} as FormState);
  return (
    <form action={action} className="grid gap-3">
      <label>Business name<input className={input} name="name" autoComplete="organization" required maxLength={100} /></label>
      <label>Timezone<input className={input} name="timezone" placeholder="Africa/Nairobi" required maxLength={80} /></label>
      <label>Currency code<input className={input} name="currency" defaultValue="USD" required pattern="[A-Za-z]{3}" /></label>
      <label>Opening date<input className={input} name="opening_date" type="date" required /></label>
      <label>Opening cash balance<input className={input} name="opening_balance" inputMode="decimal" defaultValue="0.00" required /></label>
      {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
      <button className={button} disabled={pending}>{pending ? "Creating..." : "Create workspace"}</button>
    </form>
  );
}

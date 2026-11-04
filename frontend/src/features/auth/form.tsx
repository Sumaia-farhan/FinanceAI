"use client";

import Link from "next/link";
import { useActionState } from "react";
import { submitAuth, type FormState } from "./actions";

const titles = {
  signin: "Sign in",
  signup: "Create an account",
  recover: "Reset your password",
  update: "Set a new password",
};

export function AuthForm({ mode }: { mode: keyof typeof titles }) {
  const [state, action, pending] = useActionState(submitAuth, {} as FormState);
  const newPassword = mode === "signup" || mode === "update";

  return (
    <main className="mx-auto max-w-md px-6 py-16">
      <h1 className="mb-6 text-3xl font-semibold">{titles[mode]}</h1>
      <form action={action} className="grid gap-4">
        <input type="hidden" name="mode" value={mode} />
        {mode !== "update" && (
          <label className="grid gap-1">
            Email
            <input className="rounded border p-2" name="email" type="email" autoComplete="email" required />
          </label>
        )}
        {mode !== "recover" && (
          <label className="grid gap-1">
            Password
            <input className="rounded border p-2" name="password" type="password" required
              autoComplete={newPassword ? "new-password" : "current-password"}
              minLength={newPassword ? 8 : undefined} />
          </label>
        )}
        {state.error && <p role="alert" className="text-red-700">{state.error}</p>}
        {state.success && <p role="status">{state.success}</p>}
        <button className="rounded bg-slate-900 px-4 py-2 text-white disabled:opacity-50" disabled={pending}>
          {pending ? "Please wait..." : titles[mode]}
        </button>
      </form>
      <nav className="mt-5 flex flex-wrap gap-4 text-sm underline">
        {mode !== "signin" && <Link href="/auth/sign-in">Sign in</Link>}
        {mode === "signin" && <Link href="/auth/sign-up">Create an account</Link>}
        {mode === "signin" && <Link href="/auth/recover">Forgot password?</Link>}
      </nav>
    </main>
  );
}

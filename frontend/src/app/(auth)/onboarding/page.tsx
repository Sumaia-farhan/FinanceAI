import Link from "next/link";
import { signOut } from "@/features/auth/actions";
import { ProfileForm, WorkspaceForm } from "@/features/onboarding/forms";
import type { Account } from "@/features/onboarding/types";
import { financeApi } from "@/lib/finance-api";

export default async function OnboardingPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const [account, query] = await Promise.all([financeApi<Account>("/me"), searchParams]);

  return (
    <main className="mx-auto max-w-xl space-y-8 px-6 py-12">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-3xl font-semibold">Your FinanceAI workspace</h1>
          <p className="mt-1">{account.email}</p>
        </div>
        <form action={signOut}><button className="underline">Sign out</button></form>
      </header>
      {query.error === "signout" && <p role="alert">Sign-out failed. Try again.</p>}
      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Profile</h2>
        <ProfileForm fullName={account.profile.full_name} />
      </section>
      {account.organizations.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-xl font-semibold">Choose a workspace</h2>
          <ul className="space-y-2">
            {account.organizations.map((workspace) => (
              <li key={workspace.id}>
                <Link className="underline" href={`/dashboard/${workspace.id}`}>{workspace.name}</Link>
                {" "}<span className="text-sm text-slate-600">({workspace.role})</span>
              </li>
            ))}
          </ul>
        </section>
      )}
      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Create a workspace</h2>
        {account.profile.full_name ? <WorkspaceForm /> : <p>Save your name to continue.</p>}
      </section>
    </main>
  );
}

import Link from "next/link";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-3xl flex-col justify-center gap-4 px-6">
      <h1 className="text-4xl font-semibold tracking-tight text-slate-950">FinanceAI</h1>
      <p className="max-w-lg text-lg text-slate-700">
        A financial workspace for small businesses to track cash flow, expenses, and budgets.
      </p>
      <nav className="mt-2 flex gap-4">
        <Link className="rounded bg-slate-900 px-4 py-2 text-white" href="/auth/sign-in">Sign in</Link>
        <Link className="px-4 py-2 underline" href="/auth/sign-up">Create an account</Link>
      </nav>
    </main>
  );
}

import Link from "next/link";

export function WorkspaceNav({ base, current }: { base: string; current: "dashboard" | "transactions" | "budgets" | "invoices" | "receipts" | "reports" | "access" | "assistant" }) {
  const links = [
    { label: "Dashboard", key: "dashboard", href: base },
    { label: "Transactions", key: "transactions", href: `${base}/transactions` },
    { label: "Budgets", key: "budgets", href: `${base}/budgets` },
    { label: "Invoices", key: "invoices", href: `${base}/invoices` },
    { label: "Receipts", key: "receipts", href: `${base}/receipts` },
    { label: "Reports", key: "reports", href: `${base}/reports` },
    { label: "Assistant", key: "assistant", href: `${base}/assistant` },
    { label: "Access", key: "access", href: `${base}/access` },
  ];
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-3 px-5 py-4 sm:px-8">
        <Link href="/" className="font-semibold tracking-tight">FinanceAI</Link>
        <nav aria-label="Workspace" className="flex flex-wrap gap-4 text-sm">
          {links.map(({ label, key, href }) => (
            <Link key={key} href={href} aria-current={current === key ? "page" : undefined}
              className={current === key ? "font-semibold text-teal-800 underline underline-offset-4" : "text-slate-700 hover:underline"}>
              {label}
            </Link>
          ))}
        </nav>
        <Link className="ml-auto text-sm font-medium text-teal-800 hover:underline" href="/onboarding">
          Switch workspace
        </Link>
      </div>
    </header>
  );
}

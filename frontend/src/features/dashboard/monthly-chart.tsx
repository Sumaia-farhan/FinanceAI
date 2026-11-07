"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, XAxis, YAxis } from "recharts";
import { formatMoney, formatMonth } from "./format";
import type { TrendPoint } from "./types";

export function MonthlyChart({ points, currency }: { points: TrendPoint[]; currency: string }) {
  const chart = points.map((point) => ({
    month: formatMonth(point.period_start),
    income: Number(point.income),
    expenses: Number(point.expenses),
  }));

  return (
    <section className="min-w-0 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
      <h2 className="text-lg font-semibold text-slate-950">Monthly trends</h2>
      <div className="mt-3 flex gap-5 text-sm text-slate-700">
        <span className="flex items-center gap-2">
          <span className="size-2.5 rounded-sm bg-teal-700" aria-hidden="true" /> Income
        </span>
        <span className="flex items-center gap-2">
          <span className="size-2.5 rounded-sm bg-indigo-400" aria-hidden="true" /> Expenses
        </span>
      </div>
      <div className="mt-4 h-60 min-w-0" aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chart} accessibilityLayer={false}>
            <CartesianGrid stroke="#e2e8f0" vertical={false} />
            <XAxis dataKey="month" tickLine={false} tick={{ fontSize: 12 }} />
            <YAxis
              tickLine={false}
              tick={{ fontSize: 11 }}
              width={54}
              tickFormatter={(value: number) => Intl.NumberFormat("en", { notation: "compact" }).format(value)}
            />
            <Bar dataKey="income" fill="#0f766e" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            <Bar dataKey="expenses" fill="#818cf8" radius={[4, 4, 0, 0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details className="mt-3 border-t border-slate-200 pt-3">
        <summary className="w-fit cursor-pointer text-sm font-medium text-slate-700">View exact monthly totals</summary>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-sm tabular-nums">
            <thead><tr>
              <th scope="col" className="py-2">Month</th>
              <th scope="col" className="py-2 text-right">Income</th>
              <th scope="col" className="py-2 text-right">Expenses</th>
            </tr></thead>
            <tbody>
              {points.map((point) => (
                <tr key={point.period_start} className="border-t border-slate-100">
                  <th scope="row" className="py-2 font-normal">{formatMonth(point.period_start)}</th>
                  <td className="py-2 pl-3 text-right">{formatMoney(point.income, currency)}</td>
                  <td className="py-2 pl-3 text-right">{formatMoney(point.expenses, currency)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}

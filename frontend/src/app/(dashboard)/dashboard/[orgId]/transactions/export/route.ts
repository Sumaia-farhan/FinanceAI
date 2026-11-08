import { financeResponse, FinanceApiError } from "@/lib/finance-api";
import { transactionFilters } from "@/features/transactions/filters";

export async function GET(request: Request, { params }: { params: Promise<{ orgId: string }> }) {
  const { orgId } = await params;
  const filters = transactionFilters(new URL(request.url).searchParams, false);
  try {
    const upstream = await financeResponse(`/organizations/${encodeURIComponent(orgId)}/transactions/export?${filters}`);
    return new Response(upstream.body, {
      headers: {
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": 'attachment; filename="financeai-transactions.csv"',
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
      },
    });
  } catch (error) {
    if (!(error instanceof FinanceApiError)) throw error;
    return new Response(error.message, { status: error.status, headers: { "Cache-Control": "private, no-store" } });
  }
}

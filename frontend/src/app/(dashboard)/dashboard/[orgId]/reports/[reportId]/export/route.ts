import { financeResponse, FinanceApiError } from "@/lib/finance-api";

export async function GET(_request: Request, { params }: { params: Promise<{ orgId: string; reportId: string }> }) {
  const { orgId, reportId } = await params;
  try {
    const response = await financeResponse(
      `/organizations/${encodeURIComponent(orgId)}/reports/${encodeURIComponent(reportId)}/export`,
    );
    return new Response(response.body, { headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": 'attachment; filename="financeai-report.csv"',
      "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    } });
  } catch (error) {
    if (!(error instanceof FinanceApiError)) throw error;
    return new Response(error.message, { status: error.status, headers: { "Cache-Control": "private, no-store" } });
  }
}

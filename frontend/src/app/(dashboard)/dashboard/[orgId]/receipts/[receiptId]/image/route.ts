import { financeResponse, FinanceApiError } from "@/lib/finance-api";

export async function GET(_request: Request, { params }: { params: Promise<{ orgId: string; receiptId: string }> }) {
  const { orgId, receiptId } = await params;
  try {
    const response = await financeResponse(
      `/organizations/${encodeURIComponent(orgId)}/receipts/${encodeURIComponent(receiptId)}/image`,
    );
    return new Response(response.body, { headers: {
      "Content-Type": response.headers.get("Content-Type") ?? "application/octet-stream",
      "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    } });
  } catch (error) {
    if (!(error instanceof FinanceApiError)) throw error;
    return new Response(error.message, { status: error.status, headers: { "Cache-Control": "private, no-store" } });
  }
}

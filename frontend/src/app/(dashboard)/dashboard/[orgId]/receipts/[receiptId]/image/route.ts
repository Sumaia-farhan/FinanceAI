import { financeApi, FinanceApiError } from "@/lib/finance-api";

export async function GET(_request: Request, { params }: { params: Promise<{ orgId: string; receiptId: string }> }) {
  const { orgId, receiptId } = await params;
  const headers = { "Cache-Control": "private, no-store", "Referrer-Policy": "no-referrer" };
  try {
    const preview = await financeApi<{ url: string }>(
      `/organizations/${encodeURIComponent(orgId)}/receipts/${encodeURIComponent(receiptId)}/preview`,
    );
    return new Response(null, { status: 302, headers: { ...headers, Location: preview.url } });
  } catch (error) {
    if (!(error instanceof FinanceApiError)) throw error;
    return new Response(error.message, { status: error.status, headers });
  }
}

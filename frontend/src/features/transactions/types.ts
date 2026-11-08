export type Transaction = {
  id: string;
  type: "income" | "expense";
  amount: string;
  currency: string;
  occurred_on: string;
  category_id: string | null;
  description: string;
  merchant: string | null;
  source: "manual" | "receipt" | "invoice_payment";
  status: "posted" | "void";
};

export type TransactionPage = {
  data: Transaction[];
  meta: { page: number; limit: number; total: number };
};

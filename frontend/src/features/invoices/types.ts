export type InvoiceStatus = "draft" | "issued" | "void";

export type Invoice = {
  id: string;
  invoice_no: string;
  customer_name: string;
  customer_email: string | null;
  due_on: string;
  issued_on: string | null;
  status: InvoiceStatus;
  total: string;
  paid: string;
  outstanding: string;
  overdue: boolean;
  currency: string;
};

export type InvoiceDetail = Invoice & {
  notes: string | null;
  payments: {
    id: string; transaction_id: string; paid_on: string; amount: string;
    reference: string | null; status: "posted" | "void";
  }[];
  items: {
    id: string; position: number; description: string; quantity: string; unit_price: string; line_total: string;
  }[];
};

export type InvoicePage = { data: Invoice[]; meta: { page: number; limit: number; total: number } };

export function invoiceStatus(invoice: Invoice) {
  if (invoice.overdue) return "Overdue";
  return { draft: "Draft", issued: "Issued", void: "Voided" }[invoice.status];
}

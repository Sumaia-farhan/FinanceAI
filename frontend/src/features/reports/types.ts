import type { DashboardAnalytics } from "@/features/dashboard/types";

export type Report = {
  id: string; from_date: string; to_date: string;
  kind: "monthly" | "custom"; status: string; created_at: string;
};
export type ReportDetail = Report & { metrics: DashboardAnalytics; narrative: string | null; narrative_error: string | null };
export type ReportPage = { data: Report[]; meta: { page: number; limit: number; total: number } };

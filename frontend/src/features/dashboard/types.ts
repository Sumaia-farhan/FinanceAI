export type AnalyticsSummary = {
  currency: string;
  from_date: string;
  to_date: string;
  income: string;
  expenses: string;
  net_cash: string;
  closing_cash: string | null;
  outstanding: string | null;
};

export type TrendPoint = {
  period_start: string;
  income: string;
  expenses: string;
};

export type CategoryTotal = {
  category_id: string | null;
  name: string;
  amount: string;
};

export type DashboardAnalytics = {
  summary: AnalyticsSummary;
  trends: TrendPoint[];
  categories: CategoryTotal[];
};

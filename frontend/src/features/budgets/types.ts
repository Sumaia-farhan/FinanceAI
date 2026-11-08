export type Budget = {
  id: string;
  category_id: string;
  category_name: string;
  month: string;
  currency: string;
  limit_amount: string;
  spent: string;
  remaining: string;
  usage_percent: string;
  threshold: "on_track" | "warning" | "reached";
};

export const thresholdLabels = {
  on_track: "On track",
  warning: "80% threshold reached",
  reached: "Limit reached",
};

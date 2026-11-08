export type Category = {
  id: string;
  name: string;
  type: "income" | "expense";
  archived_at: string | null;
};

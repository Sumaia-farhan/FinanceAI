export type Workspace = {
  id: string;
  name: string;
  timezone: string;
  currency: string;
  opening_balance: string;
  opening_date: string;
  role: "owner" | "member" | "viewer";
};

export type Account = {
  email: string;
  profile: { id: string; full_name: string; avatar_url: string | null };
  organizations: Workspace[];
};

const filterNames = ["q", "type", "category_id", "from", "to", "status"] as const;

export function transactionFilters(input: URLSearchParams, includePage: boolean) {
  const result = new URLSearchParams();
  for (const key of filterNames) {
    const value = input.get(key)?.trim();
    if (value) result.set(key, value);
  }
  const page = input.get("page");
  if (includePage && page && /^[1-9][0-9]{0,5}$/.test(page)) result.set("page", page);
  return result;
}

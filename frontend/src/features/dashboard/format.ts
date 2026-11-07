export function formatMoney(value: string, currency: string) {
  const [whole, fraction = "00"] = value.split(".");
  const integer = whole === "-0" ? -0 : BigInt(whole);
  return new Intl.NumberFormat("en", {
    style: "currency",
    currency,
    currencyDisplay: "code",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).formatToParts(integer).map((part) => part.type === "fraction" ? fraction : part.value).join("");
}

export function formatMonth(period: string) {
  return new Intl.DateTimeFormat("en", {
    month: "short", year: "2-digit", timeZone: "UTC",
  }).format(new Date(`${period}T00:00:00Z`));
}

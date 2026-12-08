const grouped = new Intl.NumberFormat("en-US");
const compact = new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 });

export const num = (value: number | null | undefined) => (value == null ? "not read" : grouped.format(value));
export const short = (value: number) => (Math.abs(value) >= 10000 ? compact.format(value) : grouped.format(value));
export const share = (part: number, whole: number) => (whole ? Math.round((part / whole) * 100) : 0);

export function change(now: number | null | undefined, before: number | null | undefined, unit = "") {
  if (now == null || before == null) return "";
  const diff = Math.round((now - before) * 10) / 10;
  if (diff === 0) return "no change";
  return `${diff > 0 ? "+" : "-"}${grouped.format(Math.abs(diff))}${unit}`;
}

const at = (iso: string) => new Date(`${iso.slice(0, 10)}T12:00:00Z`);
export const day = (iso: string) => at(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
export const dayShort = (iso: string) => at(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
export const weekOf = (iso: string, lead = "Week") => `${lead} of ${day(iso)}`;

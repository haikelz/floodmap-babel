import type { FloodEvent, FloodType, Meta, Source } from "./types";

export const MONTHS = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "Mei",
  "Jun",
  "Jul",
  "Agu",
  "Sep",
  "Okt",
  "Nov",
  "Des",
];

const longDate = new Intl.DateTimeFormat("id-ID", {
  day: "numeric",
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});
const number = new Intl.NumberFormat("id-ID");

/** "8 Desember 2025", or "2023" when only the year is known. */
export function formatDate(date: string): string {
  return date.length === 4
    ? date
    : longDate.format(new Date(date + "T00:00:00Z"));
}

/** "11–13 Desember 2026" for a range inside one month. */
export function formatRange(start: string, end: string): string {
  if (start === end) return formatDate(start);
  const [a, b] = [start, end].map((d) => new Date(d + "T00:00:00Z"));
  if (a.getUTCMonth() === b.getUTCMonth())
    return `${a.getUTCDate()}–${formatDate(end)}`;
  return `${formatDate(start)} – ${formatDate(end)}`;
}

export const formatNumber = (n: number) => number.format(n);

export const TYPE_LABEL: Record<FloodType, string> = {
  banjir: "banjir",
  rob: "banjir rob",
  bandang: "banjir bandang",
};

/** "air sampai 50 cm · 674 rumah · 2.322 jiwa" */
export function impact(e: FloodEvent): string {
  const parts = [];
  if (e.depth_cm) parts.push(`air sampai ${e.depth_cm} cm`);
  if (e.houses) parts.push(`${formatNumber(e.houses)} rumah`);
  if (e.people) parts.push(`${formatNumber(e.people)} jiwa`);
  return parts.join(" · ");
}

export function sourceLabel(s: Source, meta: Meta): string {
  return s.title ?? meta.sources.find((m) => m.id === s.id)?.title ?? s.id;
}

/** Most recent first; a year-only date sorts as the end of that year. */
export function byDateDesc(a: FloodEvent, b: FloodEvent): number {
  const key = (e: FloodEvent) =>
    e.date.length === 4 ? e.date + "-12-31" : e.date;
  return key(b).localeCompare(key(a));
}

export const normalize = (s: string) =>
  s
    .toLowerCase()
    .replace(/^(desa|kelurahan|kel\.?|ds\.?)\s+/, "")
    .replace(/[^a-z0-9]/g, "");

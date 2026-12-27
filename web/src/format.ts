import type { AgencyRow, Status } from "./api";

export const STATUS_LABEL: Record<Status, string> = {
  active: "Active",
  trialing: "Trialing",
  expired: "Expired",
  suspended: "Suspended",
};

export function money(minor: number, currency: string): string {
  const digits = new Intl.NumberFormat("en", { style: "currency", currency }).resolvedOptions().maximumFractionDigits ?? 2;
  const value = minor / 10 ** digits;
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency,
    minimumFractionDigits: Number.isInteger(value) ? 0 : digits,
  }).format(value);
}

export const day = (value: string) =>
  new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" }).format(new Date(value));

export const dayTime = (value: string) =>
  new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(value));

/** "cancel_subscription" as "Cancel subscription". */
export const words = (value: string) => {
  const text = value.replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
};

/** Until when, and because of what, an agency has access. */
export function accessLabel(a: AgencyRow, now = new Date()): string {
  if (a.status === "suspended") return a.suspended_reason ?? "Suspended";
  if (a.status === "trialing") return a.days_left === 1 ? "Trial ends in 1 day" : `Trial ends in ${a.days_left} days`;
  const paid = a.paid_until ? new Date(a.paid_until) : null;
  const free = a.comp_until ? new Date(a.comp_until) : null;
  if (a.status === "active") return free && (!paid || free > paid) ? `Free until ${day(a.comp_until!)}` : `Paid until ${day(a.paid_until!)}`;
  const ends = [a.trial_ends_at, a.paid_until, a.comp_until].filter((d): d is string => d !== null && new Date(d) <= now);
  return `Ended ${day(ends.sort((x, y) => Date.parse(x) - Date.parse(y)).at(-1) ?? a.trial_ends_at)}`;
}

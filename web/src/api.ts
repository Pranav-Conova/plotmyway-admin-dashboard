import { useMutation, useQueryClient } from "@tanstack/react-query";

export type Status = "active" | "trialing" | "expired" | "suspended";

export type AgencyRow = {
  id: string;
  name: string;
  created_at: string;
  owner_email: string | null;
  members: number;
  itineraries: number;
  last_active_at: string | null;
  status: Status;
  days_left: number | null;
  trial_ends_at: string;
  paid_until: string | null;
  comp_until: string | null;
  suspended_reason: string | null;
  plan: string | null;
  subscription_status: string | null;
  flagged: boolean;
};

export type Subscription = {
  id: string;
  gateway_subscription_id: string;
  plan: string | null;
  status: string;
  amount_minor: number;
  currency: string;
  started_at: string;
  next_billing_date: string | null;
  cancel_at_period_end: boolean;
  cancelled_at: string | null;
  cancel_feedback: string | null;
  cancel_comment: string | null;
  is_duplicate: boolean;
  synced_at: string;
};

export type Payment = {
  id: string;
  agency_id: string;
  agency_name: string | null;
  gateway_payment_id: string;
  amount_minor: number;
  currency: string;
  status: string;
  refund_status: string | null;
  method: string | null;
  created_at: string;
};

export type AgencyDetail = AgencyRow & {
  member_list: { email: string; name: string | null; role: string; last_login_at: string | null }[];
  subscriptions: Subscription[];
  payments: Payment[];
  claims: {
    id: string;
    outcome: string;
    reason: string | null;
    canonical_email: string;
    ip: string | null;
    created_at: string;
    matched_agency_id: string | null;
    matched_agency_name: string | null;
    reviewed_at: string | null;
  }[];
  actions: { id: string; action: string; detail: Record<string, unknown>; admin_email: string; created_at: string }[];
};

export type Plan = {
  id: string;
  name: string;
  description: string;
  amount_minor: number;
  currency: string;
  seats: number;
  agency_id: string | null;
  agency_name: string | null;
  retired_at: string | null;
  subscribers: number;
};

export type BillingEvent = {
  id: string;
  type: string;
  gateway_subscription_id: string | null;
  received_at: string;
  processed_at: string | null;
  error: string | null;
};

export type Ending = { agency_id: string; agency_name: string; at: string; note: string | null };

export type Overview = {
  agencies: Record<Status, number>;
  monthly_revenue_minor: number;
  subscribers: number;
  trials_ending: Ending[];
  payments_failing: Ending[];
  cancellations: Ending[];
  duplicates_to_refund: number;
  events_failed: number;
  claims_to_review: number;
};

/** Calls our API. Throws an Error with a message for people. Signed out: goes to /login. */
export async function call<T>(path: string, body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api/${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: { "X-Requested-With": "fetch", "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("We couldn't reach the server. Check your connection and try again.");
  }
  if (res.status === 401 && window.location.pathname !== "/login") window.location.assign("/login");
  if (!res.ok) {
    const detail = (await res.json().catch(() => null))?.detail;
    throw new Error(typeof detail === "string" ? detail : "Something went wrong. Check what you entered and try again.");
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

/** A change. Everything on the page is read again afterwards, also when it failed: the main
 * app may have done part of it. */
export function useAction() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ path, body }: { path: string; body?: unknown }) => call<void>(path, body ?? {}),
    onSettled: () => queryClient.invalidateQueries(),
  });
}

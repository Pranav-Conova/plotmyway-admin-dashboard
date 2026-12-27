import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { call, type Ending, type Overview, type Status } from "../api";
import { day, money, STATUS_LABEL, words } from "../format";
import { Card, Loaded } from "../ui";

function Stat({ label, value, to }: { label: string; value: string | number; to?: string }) {
  const body = (
    <>
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{value}</p>
    </>
  );
  return to ? (
    <Link to={to} className="bg-white p-5 hover:bg-accent-soft">
      {body}
    </Link>
  ) : (
    <div className="bg-white p-5">{body}</div>
  );
}

function EndingList({ items, empty }: { items: Ending[]; empty: string }) {
  if (items.length === 0) return <p className="text-sm text-muted">{empty}</p>;
  return (
    <ul className="grid gap-2 text-sm">
      {items.map((e, i) => (
        <li key={i} className="flex justify-between gap-3">
          <span className="min-w-0">
            <Link to={`/agencies/${e.agency_id}`} className="link">
              {e.agency_name}
            </Link>
            {e.note && <span className="block text-muted">{words(e.note)}</span>}
          </span>
          <span className="shrink-0 text-muted">{day(e.at)}</span>
        </li>
      ))}
    </ul>
  );
}

export function OverviewPage() {
  const query = useQuery({ queryKey: ["overview"], queryFn: () => call<Overview>("overview") });
  return (
    <Loaded query={query}>
      {(o) => {
        const todo = [
          [o.duplicates_to_refund, "double payment to refund", "double payments to refund", "/payments?show=to_refund"],
          [o.events_failed, "webhook failed", "webhooks failed", "/events?failed=1"],
          [o.claims_to_review, "trial check to review", "trial checks to review", "/agencies?flagged=1"],
        ] as const;
        const open = todo.filter(([n]) => n > 0);
        return (
          <div className="grid gap-5">
            <h1 className="text-2xl font-semibold tracking-tight">Overview</h1>
            {open.length > 0 && (
              <ul className="flex flex-wrap gap-x-6 gap-y-2 bg-amber-50 p-4 text-sm font-medium text-amber-900">
                {open.map(([n, one, many, to]) => (
                  <li key={to}>
                    <Link to={to} className="underline underline-offset-2">
                      {n} {n === 1 ? one : many}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
            <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
              <Stat label="Monthly revenue, before tax" value={money(o.monthly_revenue_minor, "USD")} />
              <Stat label="Paying agencies" value={o.subscribers} />
              {(Object.keys(STATUS_LABEL) as Status[]).map((s) => (
                <Stat key={s} label={STATUS_LABEL[s]} value={o.agencies[s]} to={`/agencies?status=${s}`} />
              ))}
            </div>
            <div className="grid gap-5 lg:grid-cols-3">
              <Card title="Payments failing">
                <EndingList items={o.payments_failing} empty="None." />
              </Card>
              <Card title="Trials ending in 3 days">
                <EndingList items={o.trials_ending} empty="None." />
              </Card>
              <Card title="Cancelled in the last 30 days">
                <EndingList items={o.cancellations} empty="None." />
              </Card>
            </div>
          </div>
        );
      }}
    </Loaded>
  );
}

import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router";
import { call, type AgencyDetail, type Subscription } from "../api";
import { accessLabel, day, dayTime, money, words } from "../format";
import { PaymentsTable } from "../PaymentsTable";
import { ActionButton, Card, Field, Loaded, Pill, ReasonField, StatusPill, Table } from "../ui";

const LIVE = ["active", "past_due", "on_hold", "paused"];

export function AgencyPage() {
  const { id } = useParams();
  const query = useQuery({ queryKey: ["agency", id], queryFn: () => call<AgencyDetail>(`agencies/${id}`) });
  return (
    <Loaded query={query}>
      {(a) => (
        <div className="grid gap-5">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-semibold tracking-tight">{a.name}</h1>
            <StatusPill status={a.status} />
            <span className="text-sm text-muted">
              {accessLabel(a)} · Joined {day(a.created_at)} · {a.itineraries} trips
            </span>
          </div>
          <Access agency={a} />
          {a.subscriptions.map((s) => (
            <SubscriptionCard key={s.id} subscription={s} />
          ))}
          <Card title="Payments">
            <PaymentsTable payments={a.payments} />
          </Card>
          <Card title="People">
            <Table head={["Email", "Name", "Role", "Last sign-in"]} empty="Nobody.">
              {a.member_list.map((m) => (
                <tr key={m.email}>
                  <td>{m.email}</td>
                  <td>{m.name ?? "–"}</td>
                  <td>{words(m.role)}</td>
                  <td>{m.last_login_at ? day(m.last_login_at) : "–"}</td>
                </tr>
              ))}
            </Table>
          </Card>
          <Card title="Trial checks">
            <Table head={["Result", "Why", "Email", "IP address", "When", ""]} empty="None.">
              {a.claims.map((c) => (
                <tr key={c.id}>
                  <td>
                    <Pill tone={c.outcome === "granted" ? "green" : c.outcome === "blocked" ? "red" : "amber"}>{words(c.outcome)}</Pill>
                  </td>
                  <td>
                    {c.reason ?? "–"}{" "}
                    {c.matched_agency_id && (
                      <Link to={`/agencies/${c.matched_agency_id}`} className="link">
                        {c.matched_agency_name}
                      </Link>
                    )}
                  </td>
                  <td>{c.canonical_email}</td>
                  <td>{c.ip ?? "–"}</td>
                  <td>{day(c.created_at)}</td>
                  <td>
                    {c.outcome !== "granted" &&
                      (c.reviewed_at ? (
                        "Reviewed"
                      ) : (
                        <ActionButton label="Mark reviewed" text="This only clears the flag. To give them access, extend the trial." path={`claims/${c.id}/review`} className="link" />
                      ))}
                  </td>
                </tr>
              ))}
            </Table>
          </Card>
          <Card title="Admin history">
            <Table head={["When", "Who", "What", "Details"]} empty="Nothing yet.">
              {a.actions.map((x) => (
                <tr key={x.id}>
                  <td className="whitespace-nowrap">{dayTime(x.created_at)}</td>
                  <td>{x.admin_email}</td>
                  <td>{words(x.action)}</td>
                  <td className="break-words text-muted">
                    {Object.entries(x.detail)
                      .filter(([, v]) => v !== null)
                      .map(([k, v]) => `${words(k)}: ${v}`)
                      .join(" · ")}
                  </td>
                </tr>
              ))}
            </Table>
          </Card>
        </div>
      )}
    </Loaded>
  );
}

function Access({ agency }: { agency: AgencyDetail }) {
  const path = `agencies/${agency.id}`;
  return (
    <Card title="Access">
      <div className="flex flex-wrap gap-2">
        <ActionButton
          label="Extend trial"
          text="Counts from today if the trial is over, or from its end if it isn't."
          path={`${path}/extend-trial`}
          body={(f) => ({ days: Number(f.get("days")) })}
        >
          <Field label="Days">
            <input name="days" type="number" min={1} max={90} defaultValue={7} required className="input" />
          </Field>
        </ActionButton>
        <ActionButton
          label="Give free access"
          text="They can use everything until the end of this day without paying. A running subscription still charges."
          path={`${path}/free-access`}
          body={(f) => ({ until: new Date(`${f.get("until")}T23:59:59`).toISOString() })}
        >
          <Field label="Until">
            <input name="until" type="date" required min={new Date().toLocaleDateString("en-CA")} className="input" />
          </Field>
        </ActionButton>
        {agency.comp_until && <ActionButton label="End free access" path={`${path}/free-access`} body={() => ({ until: null })} />}
        {agency.status === "suspended" ? (
          <ActionButton label="Unsuspend" path={`${path}/unsuspend`} className="btn btn-primary" />
        ) : (
          <ActionButton
            label="Suspend"
            title={`Suspend ${agency.name}?`}
            text="Everyone there is locked out and their customer links stop working at once. A subscription keeps charging until you cancel it."
            path={`${path}/suspend`}
            body={(f) => ({ reason: f.get("reason") })}
            danger
            className="btn text-red-700"
          >
            <ReasonField />
          </ActionButton>
        )}
      </div>
    </Card>
  );
}

function SubscriptionCard({ subscription: s }: { subscription: Subscription }) {
  const live = LIVE.includes(s.status);
  const facts: [string, string | null][] = [
    ["Price", `${money(s.amount_minor, s.currency)} a month`],
    ["Started", day(s.started_at)],
    [s.cancel_at_period_end ? "Ends" : "Next payment", live && s.next_billing_date ? day(s.next_billing_date) : null],
    ["Cancelled", s.cancelled_at && day(s.cancelled_at)],
    ["Reason", s.cancel_feedback && words(s.cancel_feedback)],
    ["Comment", s.cancel_comment],
    ["Last checked", dayTime(s.synced_at)],
    ["Dodo ID", s.gateway_subscription_id],
  ];
  return (
    <Card
      title={`Subscription: ${s.plan ?? "unknown plan"}`}
      action={
        <span className="flex gap-2">
          {s.is_duplicate && <Pill tone="amber">Bought twice, refund it</Pill>}
          <Pill tone={s.status === "active" ? "green" : live ? "red" : "gray"}>{words(s.status)}</Pill>
        </span>
      }
    >
      <dl className="flex flex-wrap gap-x-10 gap-y-3 text-sm">
        {facts
          .filter(([, value]) => value)
          .map(([label, value]) => (
            <div key={label}>
              <dt className="text-muted">{label}</dt>
              <dd className="font-medium break-all">{value}</dd>
            </div>
          ))}
      </dl>
      <div className="flex flex-wrap gap-2">
        <ActionButton label="Check with Dodo" text="Reads the subscription and its payments again, and updates their access." path={`subscriptions/${s.id}/sync`} />
        {live && (
          <ActionButton
            label="Cancel subscription"
            text="They keep the time they've paid for. This doesn't refund anything."
            path={`subscriptions/${s.id}/cancel`}
            body={(f) => ({ reason: f.get("reason"), immediately: f.has("immediately") })}
            danger
            className="btn text-red-700"
          >
            <ReasonField />
            <label className="flex items-center gap-2">
              <input type="checkbox" name="immediately" /> End it now, not at the next payment date
            </label>
          </ActionButton>
        )}
      </div>
    </Card>
  );
}

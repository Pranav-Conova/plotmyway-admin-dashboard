import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router";
import { call, type BillingEvent } from "../api";
import { dayTime } from "../format";
import { ActionButton, Loaded, Pill, Table } from "../ui";

export function EventsPage() {
  const [params, setParams] = useSearchParams();
  const failed = params.has("failed");
  const query = useQuery({ queryKey: ["events", failed], queryFn: () => call<BillingEvent[]>(`events?failed=${failed}`) });
  return (
    <div className="grid gap-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Webhooks</h1>
        <p className="mt-1 text-sm text-muted">What Dodo told us, newest first. Failed ones are tried again every hour.</p>
      </div>
      <div className="grid gap-4 bg-white p-5">
        <label className="flex items-center gap-2 text-sm font-medium">
          <input type="checkbox" checked={failed} onChange={(e) => setParams(e.target.checked ? { failed: "1" } : {})} /> Only failed
        </label>
        <Loaded query={query}>
          {(rows) => (
            <Table head={["Received", "Event", "Subscription", "Result", ""]} empty={failed ? "None failed." : "Nothing received yet."}>
              {rows.map((e) => (
                <tr key={e.id}>
                  <td className="whitespace-nowrap">{dayTime(e.received_at)}</td>
                  <td>{e.type}</td>
                  <td className="text-muted">{e.gateway_subscription_id ?? "–"}</td>
                  <td>
                    {e.processed_at ? <Pill tone="green">Done</Pill> : <Pill tone={e.error ? "red" : "amber"}>{e.error ? "Failed" : "Waiting"}</Pill>}
                    {e.error && !e.processed_at && <span className="mt-1 block max-w-md text-xs break-words text-muted">{e.error}</span>}
                  </td>
                  <td className="text-right">{!e.processed_at && <ActionButton label="Try again" path={`events/${e.id}/retry`} className="link" />}</td>
                </tr>
              ))}
            </Table>
          )}
        </Loaded>
      </div>
    </div>
  );
}

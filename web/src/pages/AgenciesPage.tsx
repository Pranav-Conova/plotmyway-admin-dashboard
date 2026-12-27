import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useDeferredValue, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { call, type AgencyRow, type Status } from "../api";
import { accessLabel, day, STATUS_LABEL } from "../format";
import { Loaded, Pill, StatusPill, Table } from "../ui";

export function AgenciesPage() {
  const [params, setParams] = useSearchParams();
  const status = params.get("status") as Status | null;
  const flagged = params.has("flagged");
  const [q, setQ] = useState("");
  const search = new URLSearchParams({ q: useDeferredValue(q) });
  if (status) search.set("status", status);
  if (flagged) search.set("flagged", "true");
  const query = useQuery({
    queryKey: ["agencies", search.toString()],
    queryFn: () => call<AgencyRow[]>(`agencies?${search}`),
    placeholderData: keepPreviousData,
  });
  const tabs: [string, Record<string, string>, boolean][] = [
    ["All", {}, !status && !flagged],
    ...(Object.keys(STATUS_LABEL) as Status[]).map((s): [string, Record<string, string>, boolean] => [STATUS_LABEL[s], { status: s }, status === s]),
    ["To review", { flagged: "1" }, flagged],
  ];
  return (
    <div className="grid gap-5">
      <h1 className="text-2xl font-semibold tracking-tight">Agencies</h1>
      <div className="grid gap-4 bg-white p-5">
        <div className="flex flex-wrap items-center gap-3">
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Agency or member email" aria-label="Search" className="input sm:max-w-xs" />
          <div className="flex flex-wrap gap-1">
            {tabs.map(([label, to, on]) => (
              <button
                key={label}
                type="button"
                aria-pressed={on}
                onClick={() => setParams(to)}
                className={`px-3 py-1.5 text-sm font-medium ${on ? "bg-accent-soft text-accent" : "hover:bg-canvas"}`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        <Loaded query={query}>
          {(rows) => (
            <Table head={["Agency", "Status", "Access", "Plan", "People", "Trips", "Last active", "Joined"]} empty="No agencies match.">
              {rows.map((a) => (
                <tr key={a.id}>
                  <td>
                    <Link to={`/agencies/${a.id}`} className="link">
                      {a.name}
                    </Link>{" "}
                    {a.flagged && <Pill tone="amber">Review</Pill>}
                    <span className="block text-muted">{a.owner_email}</span>
                  </td>
                  <td>
                    <StatusPill status={a.status} />
                  </td>
                  <td>{accessLabel(a)}</td>
                  <td>{a.plan ?? "–"}</td>
                  <td>{a.members}</td>
                  <td>{a.itineraries}</td>
                  <td className="whitespace-nowrap">{a.last_active_at ? day(a.last_active_at) : "–"}</td>
                  <td className="whitespace-nowrap">{day(a.created_at)}</td>
                </tr>
              ))}
            </Table>
          )}
        </Loaded>
      </div>
    </div>
  );
}

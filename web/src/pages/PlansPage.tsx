import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { call, type AgencyRow, type Plan } from "../api";
import { money } from "../format";
import { ActionButton, Field, Loaded, Pill, Table } from "../ui";

export function PlansPage() {
  const plans = useQuery({ queryKey: ["plans"], queryFn: () => call<Plan[]>("plans") });
  return (
    <div className="grid gap-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Plans</h1>
          <p className="mt-1 max-w-2xl text-sm text-muted">
            A price can't be edited, so agencies already paying keep theirs. To change one, add the new plan and take the old one off sale.
          </p>
        </div>
        <NewPlan />
      </div>
      <div className="bg-white p-5">
        <Loaded query={plans}>
          {(rows) =>
            rows.length === 0 ? (
              <div className="grid justify-items-start gap-3 text-sm">
                <p>No plans yet, so nobody can subscribe.</p>
                <ActionButton label="Add Solo and Team" text="Creates the plans shown on the website, here and at Dodo." path="plans/defaults" className="btn btn-primary" />
              </div>
            ) : (
              <Table head={["Plan", "Price", "People", "For", "Agencies on it", ""]} empty="">
                {rows.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <span className="font-medium">{p.name}</span>
                      <span className="block text-muted">{p.description}</span>
                    </td>
                    <td className="whitespace-nowrap">{money(p.amount_minor, p.currency)} a month</td>
                    <td>{p.seats}</td>
                    <td>
                      {p.agency_id ? (
                        <Link to={`/agencies/${p.agency_id}`} className="link">
                          {p.agency_name}
                        </Link>
                      ) : (
                        "Everyone"
                      )}
                    </td>
                    <td>{p.subscribers}</td>
                    <td className="text-right">
                      {p.retired_at ? (
                        <Pill tone="gray">Off sale</Pill>
                      ) : (
                        <ActionButton
                          label="Take off sale"
                          title={`Take ${p.name} off sale?`}
                          text="Nobody new can choose it. Agencies already on it keep it and its price."
                          path={`plans/${p.id}/retire`}
                          className="link"
                        />
                      )}
                    </td>
                  </tr>
                ))}
              </Table>
            )
          }
        </Loaded>
      </div>
    </div>
  );
}

function NewPlan() {
  const agencies = useQuery({ queryKey: ["agencies", ""], queryFn: () => call<AgencyRow[]>("agencies") });
  return (
    <ActionButton
      label="Add plan"
      text="It goes on sale at once."
      path="plans"
      className="btn btn-primary"
      body={(f) => ({
        name: f.get("name"),
        description: f.get("description"),
        amount_minor: Math.round(Number(f.get("price")) * 100),
        seats: Number(f.get("seats")),
        agency_id: f.get("agency_id") || null,
      })}
    >
      <Field label="Name">
        <input name="name" required maxLength={80} className="input" />
      </Field>
      <Field label="Description">
        <input name="description" maxLength={300} className="input" />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="US dollars a month">
          <input name="price" type="number" min={1} max={10000} step="0.01" required className="input" />
        </Field>
        <Field label="People">
          <input name="seats" type="number" min={1} max={1000} required className="input" />
        </Field>
      </div>
      <Field label="Who can choose it">
        <select name="agency_id" className="input">
          <option value="">Everyone</option>
          {agencies.data?.map((a) => (
            <option key={a.id} value={a.id}>
              Only {a.name} ({a.owner_email})
            </option>
          ))}
        </select>
      </Field>
    </ActionButton>
  );
}

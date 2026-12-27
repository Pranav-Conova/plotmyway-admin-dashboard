import { Link } from "react-router";
import type { Payment } from "./api";
import { day, money, words } from "./format";
import { ActionButton, PaymentPill, ReasonField, Table } from "./ui";

export function PaymentsTable({ payments, showAgency }: { payments: Payment[]; showAgency?: boolean }) {
  return (
    <Table head={[...(showAgency ? ["Agency"] : []), "Date", "Amount", "Status", "Method", "Dodo ID", ""]} empty="No payments.">
      {payments.map((p) => (
        <tr key={p.id}>
          {showAgency && (
            <td>
              <Link to={`/agencies/${p.agency_id}`} className="link">
                {p.agency_name}
              </Link>
            </td>
          )}
          <td className="whitespace-nowrap">{day(p.created_at)}</td>
          <td className="whitespace-nowrap">{money(p.amount_minor, p.currency)}</td>
          <td>
            <PaymentPill status={p.status} refund={p.refund_status} />
          </td>
          <td>{p.method ? words(p.method) : "–"}</td>
          <td className="text-muted">{p.gateway_payment_id}</td>
          <td className="text-right">
            {p.status === "succeeded" && !p.refund_status && p.amount_minor > 0 && (
              <ActionButton
                label="Refund"
                title={`Refund ${money(p.amount_minor, p.currency)}?`}
                text="The whole amount goes back to them and can't be taken again. Their subscription keeps running: cancel it too if they're leaving."
                path={`payments/${p.id}/refund`}
                body={(f) => ({ reason: f.get("reason") })}
                danger
                className="link"
              >
                <ReasonField />
              </ActionButton>
            )}
          </td>
        </tr>
      ))}
    </Table>
  );
}

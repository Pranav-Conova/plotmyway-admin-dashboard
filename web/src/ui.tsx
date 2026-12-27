import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import type { UseQueryResult } from "@tanstack/react-query";
import { useAction, type Status } from "./api";
import { STATUS_LABEL } from "./format";
import { LOGO_HEIGHT, LOGO_LETTERS, LOGO_WIDTH } from "./logoLetters";

export function Logo({ className = "" }: { className?: string }) {
  return (
    <svg viewBox={`0 0 ${LOGO_WIDTH} ${LOGO_HEIGHT}`} role="img" aria-label="PlotMyWay" className={`fill-logo ${className}`}>
      {LOGO_LETTERS.map((l) => (
        <path key={l.id} d={l.shape} fillRule="evenodd" />
      ))}
    </svg>
  );
}

const TONES = {
  green: "bg-green-50 text-green-700",
  blue: "bg-blue-50 text-blue-700",
  amber: "bg-amber-50 text-amber-800",
  red: "bg-red-50 text-red-700",
  gray: "bg-tile text-muted",
};
type Tone = keyof typeof TONES;

export function Pill({ tone, children }: { tone: Tone; children: ReactNode }) {
  return <span className={`inline-block px-2 py-0.5 text-xs font-semibold whitespace-nowrap ${TONES[tone]}`}>{children}</span>;
}

const STATUS_TONE: Record<Status, Tone> = { active: "green", trialing: "blue", expired: "gray", suspended: "red" };
export const StatusPill = ({ status }: { status: Status }) => <Pill tone={STATUS_TONE[status]}>{STATUS_LABEL[status]}</Pill>;

export function PaymentPill({ status, refund }: { status: string; refund: string | null }) {
  if (refund) return <Pill tone="gray">{refund === "full" ? "Refunded" : "Partly refunded"}</Pill>;
  if (status === "succeeded") return <Pill tone="green">Paid</Pill>;
  return <Pill tone={status === "failed" ? "red" : "amber"}>{status}</Pill>;
}

export function Card({ title, action, children }: { title: string; action?: ReactNode; children: ReactNode }) {
  return (
    <section className="grid content-start gap-4 bg-white p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-semibold">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

export const ErrorNote = ({ error }: { error: Error | null }) =>
  error && (
    <p role="alert" className="bg-red-50 p-3 text-sm text-red-900">
      {error.message}
    </p>
  );

/** Shows a request's answer, or that it's loading or failed. */
export function Loaded<T>({ query, children }: { query: UseQueryResult<T>; children: (data: T) => ReactNode }) {
  if (query.data !== undefined) return children(query.data);
  if (query.error) return <ErrorNote error={query.error} />;
  return <div aria-label="Loading" className="h-40 animate-pulse bg-tile" />;
}

export function Table({ head, children, empty }: { head: string[]; children: ReactNode[]; empty: string }) {
  if (children.length === 0) return <p className="text-sm text-muted">{empty}</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm [&_td]:border-b [&_td]:border-line/60 [&_td]:px-3 [&_td]:py-2.5 [&_th]:bg-canvas [&_th]:px-3 [&_th]:py-2 [&_th]:font-semibold [&_th]:whitespace-nowrap">
        <thead>
          <tr>
            {head.map((h, i) => (
              <th key={i} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

/**
 * A button that asks before it acts. `children` are the pop-up's fields; `body` turns them into
 * what is sent. Closes when it worked, and shows the problem when it didn't.
 */
export function ActionButton({
  label,
  title,
  text,
  path,
  body,
  danger,
  className = "btn",
  children,
}: {
  label: string;
  title?: string;
  text?: ReactNode;
  path: string;
  body?: (fields: FormData) => unknown;
  danger?: boolean;
  className?: string;
  children?: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const action = useAction();
  useEffect(() => {
    if (open) dialog.current?.showModal();
  }, [open]);
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    action.mutate({ path, body: body?.(new FormData(e.currentTarget)) }, { onSuccess: () => dialog.current?.close() });
  };
  return (
    <>
      <button
        type="button"
        className={className}
        onClick={() => {
          action.reset();
          setOpen(true);
        }}
      >
        {label}
      </button>
      {open && (
        <dialog
          ref={dialog}
          aria-label={title ?? label}
          onClose={() => setOpen(false)}
          className="m-auto w-[min(26rem,calc(100vw-2rem))] bg-white p-0 text-left whitespace-normal backdrop:bg-black/40"
        >
          <form onSubmit={submit} className="grid gap-4 p-6 text-sm">
            <h2 className="text-base font-semibold">{title ?? label}</h2>
            {text && <p className="text-muted">{text}</p>}
            {children}
            <ErrorNote error={action.error} />
            <div className="flex justify-end gap-2">
              <button type="button" className="btn" onClick={() => dialog.current?.close()}>
                Close
              </button>
              <button disabled={action.isPending} className={`btn ${danger ? "btn-danger" : "btn-primary"}`}>
                {action.isPending ? "Working…" : label}
              </button>
            </div>
          </form>
        </dialog>
      )}
    </>
  );
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="grid gap-1.5 text-sm font-medium">
      {label}
      {children}
    </label>
  );
}

export const ReasonField = () => (
  <Field label="Reason (kept in the history)">
    <textarea name="reason" required maxLength={500} rows={2} className="input" />
  </Field>
);

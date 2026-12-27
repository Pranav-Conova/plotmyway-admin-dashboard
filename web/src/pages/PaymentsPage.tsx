import { useInfiniteQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router";
import { call, type Payment } from "../api";
import { PaymentsTable } from "../PaymentsTable";
import { ErrorNote } from "../ui";

const SHOW: Record<string, [string, string]> = {
  all: ["All", ""],
  succeeded: ["Paid", "status=succeeded"],
  failed: ["Failed", "status=failed"],
  refunded: ["Refunded", "status=refunded"],
  to_refund: ["To refund", "to_refund=true"],
};
const PAGE = 100;

export function PaymentsPage() {
  const [params, setParams] = useSearchParams();
  const show = params.get("show") ?? "all";
  const filter = (SHOW[show] ?? SHOW.all)[1];
  const query = useInfiniteQuery({
    queryKey: ["payments", filter],
    queryFn: ({ pageParam }) => call<Payment[]>(`payments?${filter}${pageParam && `&before=${pageParam}`}`),
    initialPageParam: "",
    getNextPageParam: (page) => (page.length === PAGE ? page.at(-1)!.id : undefined),
  });
  return (
    <div className="grid gap-5">
      <h1 className="text-2xl font-semibold tracking-tight">Payments</h1>
      <div className="grid gap-4 bg-white p-5">
        <div className="flex flex-wrap gap-1">
          {Object.entries(SHOW).map(([key, [label]]) => (
            <button
              key={key}
              type="button"
              aria-pressed={key === show}
              onClick={() => setParams({ show: key })}
              className={`px-3 py-1.5 text-sm font-medium ${key === show ? "bg-accent-soft text-accent" : "hover:bg-canvas"}`}
            >
              {label}
            </button>
          ))}
        </div>
        <ErrorNote error={query.error} />
        {query.data && <PaymentsTable payments={query.data.pages.flat()} showAgency />}
        {query.hasNextPage && (
          <button type="button" disabled={query.isFetching} onClick={() => query.fetchNextPage()} className="btn justify-self-center">
            Show more
          </button>
        )}
      </div>
    </div>
  );
}

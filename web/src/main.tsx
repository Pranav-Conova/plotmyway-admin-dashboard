import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, Link, Navigate, NavLink, Outlet, RouterProvider } from "react-router";
import "@fontsource/poppins/400.css";
import "@fontsource/poppins/500.css";
import "@fontsource/poppins/600.css";
import "./index.css";
import { call } from "./api";
import { AgenciesPage } from "./pages/AgenciesPage";
import { AgencyPage } from "./pages/AgencyPage";
import { EventsPage } from "./pages/EventsPage";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PaymentsPage } from "./pages/PaymentsPage";
import { PlansPage } from "./pages/PlansPage";
import { Loaded, Logo } from "./ui";

const MENU = [
  ["/", "Overview"],
  ["/agencies", "Agencies"],
  ["/payments", "Payments"],
  ["/plans", "Plans"],
  ["/events", "Webhooks"],
];

function Layout() {
  const me = useQuery({ queryKey: ["me"], queryFn: () => call<{ email: string }>("auth/me") });
  const signOut = async () => {
    await call("auth/logout", {});
    window.location.assign("/login");
  };
  return (
    <div className="min-h-dvh">
      <header className="flex flex-wrap items-center gap-x-6 gap-y-2 bg-white px-4 py-3 lg:px-8">
        <Link to="/" className="flex items-end gap-2">
          <Logo className="h-6" />
          <span className="text-sm font-medium text-muted">admin</span>
        </Link>
        <nav className="flex flex-1 flex-wrap gap-1 max-sm:order-last max-sm:basis-full">
          {MENU.map(([to, label]) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) => `px-3 py-1.5 text-sm font-medium ${isActive ? "bg-accent-soft text-accent" : "hover:bg-canvas"}`}
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <span className="truncate text-sm text-muted max-md:hidden">{me.data?.email}</span>
        <button type="button" onClick={signOut} className="link text-sm">
          Sign out
        </button>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-6 lg:px-8">
        <Loaded query={me}>{() => <Outlet />}</Loaded>
      </main>
    </div>
  );
}

const router = createBrowserRouter([
  { path: "/login", Component: LoginPage },
  {
    Component: Layout,
    children: [
      { path: "/", Component: OverviewPage },
      { path: "/agencies", Component: AgenciesPage },
      { path: "/agencies/:id", Component: AgencyPage },
      { path: "/payments", Component: PaymentsPage },
      { path: "/plans", Component: PlansPage },
      { path: "/events", Component: EventsPage },
      { path: "*", element: <Navigate to="/" replace /> },
    ],
  },
]);

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 15_000 } } });

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
);

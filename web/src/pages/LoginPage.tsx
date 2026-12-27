import { useSearchParams } from "react-router";
import { call } from "../api";
import { Logo } from "../ui";

const ERRORS: Record<string, string> = {
  not_allowed: "That Google account isn't an admin.",
  failed: "Google sign-in didn't finish. Try again.",
};

export function LoginPage() {
  const error = ERRORS[useSearchParams()[0].get("error") ?? ""];
  return (
    <main className="grid min-h-dvh place-items-center px-4">
      <div className="grid w-full max-w-sm justify-items-center gap-6 bg-white p-8 text-center">
        <Logo className="h-9" />
        <h1 className="font-semibold">Admin sign-in</h1>
        {error && (
          <p role="alert" className="bg-red-50 p-3 text-sm text-red-900">
            {error}
          </p>
        )}
        <a href="/api/auth/google/start" className="btn btn-primary w-full">
          Sign in with Google
        </a>
        {import.meta.env.DEV && (
          <form
            className="flex w-full gap-2"
            onSubmit={async (e) => {
              e.preventDefault();
              const email = new FormData(e.currentTarget).get("email");
              try {
                await call("auth/dev-login", { email });
                window.location.assign("/");
              } catch (err) {
                window.alert((err as Error).message);
              }
            }}
          >
            <input name="email" type="email" required placeholder="Local only: admin email" aria-label="Admin email" className="input" />
            <button className="btn">Go</button>
          </form>
        )}
      </div>
    </main>
  );
}

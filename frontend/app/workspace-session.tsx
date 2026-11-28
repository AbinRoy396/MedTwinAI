"use client";

import { FormEvent, ReactNode, useEffect, useState } from "react";

export type WorkspaceUser = {
  username: string;
  role: "administrator" | "clinician_reviewer" | "researcher";
};

const localApiHost = typeof window !== "undefined" && window.location.hostname === "127.0.0.1"
  ? "127.0.0.1"
  : "localhost";
export const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? `http://${localApiHost}:8000`;

export function apiFetch(url: string, options?: RequestInit) {
  return fetch(url, { ...options, credentials: "include" });
}

export default function WorkspaceSession({
  children,
}: {
  children: (user: WorkspaceUser | null, signOut: () => Promise<void>) => ReactNode;
}) {
  const [session, setSession] = useState<{ enabled: boolean; user: WorkspaceUser | null } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    apiFetch(`${apiUrl}/auth/session`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error("Session unavailable");
        setSession(await response.json());
      })
      .catch(() => {
        if (!controller.signal.aborted) setError("The API is unavailable. Start it and reload this page.");
      });
    return () => controller.abort();
  }, []);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const response = await apiFetch(`${apiUrl}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: form.get("username"), password: form.get("password") }),
      });
      if (!response.ok) {
        const result = await response.json();
        throw new Error(typeof result.detail === "string" ? result.detail : "Sign-in failed.");
      }
      setSession({ enabled: true, user: await response.json() });
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Sign-in failed.");
    } finally {
      setBusy(false);
    }
  }

  async function signOut() {
    setError("");
    try {
      const response = await apiFetch(`${apiUrl}/auth/logout`, { method: "POST" });
      if (!response.ok && response.status !== 401) throw new Error("Sign-out failed.");
      setSession({ enabled: true, user: null });
    } catch {
      setError("Could not sign out. Check the API connection and try again.");
    }
  }

  if (session && (!session.enabled || session.user)) {
    return (
      <>
        {error && <p role="alert" className="bg-red-950 p-3 text-center text-red-200">{error}</p>}
        {children(session.user, signOut)}
      </>
    );
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 p-6 text-slate-100">
      <section className="w-full max-w-md space-y-4 rounded-2xl border border-slate-700 bg-slate-900 p-6">
        <h1 className="text-2xl font-semibold">MedTwinAI workspace</h1>
        {session ? (
          <form className="space-y-4" onSubmit={signIn}>
            <label className="grid gap-1">
              Username
              <input name="username" autoComplete="username" className="rounded-lg bg-slate-950 p-3" required />
            </label>
            <label className="grid gap-1">
              Password
              <input name="password" type="password" autoComplete="current-password" className="rounded-lg bg-slate-950 p-3" required />
            </label>
            <button disabled={busy} className="rounded-lg bg-cyan-400 px-4 py-2 font-semibold text-slate-950 disabled:opacity-50">
              Sign in
            </button>
          </form>
        ) : !error && <p role="status">Connecting to the API…</p>}
        {error && <p role="alert" className="text-sm text-red-300">{error}</p>}
      </section>
    </main>
  );
}

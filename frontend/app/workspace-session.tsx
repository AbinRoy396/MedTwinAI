"use client";

import { FormEvent, ReactNode, useEffect, useState } from "react";

export type WorkspaceUser = {
  username: string;
  role: "administrator" | "clinician_reviewer" | "researcher" | "doctor" | "patient";
};

const localApiHost = typeof window !== "undefined" && window.location.hostname === "127.0.0.1"
  ? "127.0.0.1"
  : "localhost";
export const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? `http://${localApiHost}:8000`;

export function apiFetch(url: string, options?: RequestInit) {
  return fetch(url, { ...options, credentials: "include" });
}

type ResearchTimeline = {
  measurements: { name: string; value: number; unit: string; day_from_first_measurement: number }[];
};

function ResearchWorkspace({ signOut }: { signOut: () => Promise<void> }) {
  const [patients, setPatients] = useState<{ research_id: string }[]>([]);
  const [selected, setSelected] = useState("");
  const [timeline, setTimeline] = useState<ResearchTimeline | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    apiFetch(`${apiUrl}/auth/research/patients`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error();
        setPatients(await response.json());
      })
      .catch(() => { if (!controller.signal.aborted) setError("Research access is unavailable."); });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!selected) return;
    const controller = new AbortController();
    apiFetch(`${apiUrl}/auth/research/patients/${encodeURIComponent(selected)}`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error();
        const result = await response.json();
        if (!controller.signal.aborted) setTimeline(result);
      })
      .catch(() => { if (!controller.signal.aborted) setError("Consent or assignment is unavailable."); });
    return () => controller.abort();
  }, [selected]);

  return (
    <main className="min-h-screen bg-slate-950 px-5 py-8 text-slate-100">
      <section className="mx-auto max-w-7xl space-y-4 rounded-2xl border border-cyan-500/40 bg-slate-900 p-6">
        <div className="flex items-center justify-between gap-4">
          <h1 className="text-2xl font-semibold">Longitudinal measurement research</h1>
          <button onClick={signOut} className="rounded-lg border border-slate-600 px-4 py-2">Sign out</button>
        </div>
        <label className="grid gap-1">
          Consented research record
          <select value={selected} className="rounded-lg bg-slate-950 p-3" onChange={(event) => {
            setTimeline(null);
            setError("");
            setSelected(event.target.value);
          }}>
            <option value="">Select a record</option>
            {patients.map(({ research_id }) => <option key={research_id}>{research_id}</option>)}
          </select>
        </label>
        {error && <p role="alert">{error}</p>}
        {timeline && (
          <ul className="space-y-2">
            {timeline.measurements.map((item, index) => (
              <li key={index}>Day {item.day_from_first_measurement} · {item.name.replaceAll("_", " ")} · {item.value} {item.unit}</li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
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
        {session.user?.role === "researcher" ? <ResearchWorkspace signOut={signOut} /> : children(session.user, signOut)}
      </>
    );
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 p-6 text-slate-100">
      <section className="w-full max-w-md space-y-4 rounded-2xl border border-slate-700 bg-slate-900 p-6">
        <h1 className="text-2xl font-semibold">MedTwinAI workspace</h1>
        <p className="text-sm leading-6 text-slate-300">Use your assigned research account. Automated diagnoses are withheld. Keep patient identifiers out of demonstrations.</p>
        {session ? (
          <form aria-label="Workspace sign in" aria-busy={busy} className="space-y-4" onSubmit={signIn}>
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

"use client";

import { useEffect, useState } from "react";
import { apiFetch, apiUrl } from "./workspace-session";

type Activity = { id: string; kind: string; occurred_at: string; title: string; details: Record<string, unknown> };

export default function PatientActivity({ patientId, revision }: { patientId: string; revision: number }) {
  const [items, setItems] = useState<Activity[] | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    setError(false);
    apiFetch(`${apiUrl}/digital-twin/${encodeURIComponent(patientId)}/activity`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error("Activity unavailable");
        const entries: Activity[] = await response.json();
        if (!controller.signal.aborted) setItems(entries);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      });
    return () => controller.abort();
  }, [patientId, revision]);

  return (
    <section aria-labelledby="patient-activity" className="rounded-2xl border border-slate-700 bg-slate-900 p-6">
      <h2 id="patient-activity" className="text-xl font-semibold">Patient activity</h2>
      {error && <p role="alert" className="mt-2 text-red-300">Could not load patient activity.</p>}
      {!error && !items && <p role="status" className="mt-2 text-slate-300">Loading patient activity…</p>}
      {items?.length === 0 && <p className="mt-2 text-slate-300">No activity recorded.</p>}
      {!!items?.length && (
        <ol className="mt-4 max-h-[32rem] space-y-2 overflow-y-auto">
          {items.map((item) => (
            <li key={item.id} className="rounded-lg bg-slate-950 p-3 text-sm">
              <details>
                <summary className="cursor-pointer font-semibold">{item.title}</summary>
                <dl className="mt-2 space-y-1">
                  {Object.entries(item.details).filter(([, value]) => value != null && value !== "").map(([label, value]) => (
                    <div key={label}>
                      <dt className="text-slate-400">{label}</dt>
                      <dd className="whitespace-pre-wrap break-all">{typeof value === "object" ? JSON.stringify(value, null, 2) : String(value)}</dd>
                    </div>
                  ))}
                </dl>
              </details>
              <p className="mt-1 text-xs text-slate-400">
                <time dateTime={item.occurred_at}>{new Date(item.occurred_at).toLocaleString()}</time> · {item.kind.replaceAll("_", " ")}
              </p>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

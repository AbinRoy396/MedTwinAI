"use client";

import { useEffect, useState } from "react";

type Condition = { id: string; name: string; endpoint: string; example: Record<string, unknown> };
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function Home() {
  const [conditions, setConditions] = useState<Condition[]>([]);
  const [message, setMessage] = useState("Loading condition catalog...");

  useEffect(() => {
    fetch(`${apiUrl}/conditions`)
      .then((response) => response.ok ? response.json() : Promise.reject(new Error("API unavailable")))
      .then((items: Condition[]) => { setConditions(items); setMessage("Foundation ready."); })
      .catch(() => setMessage("Backend unavailable. Start the Docker stack, then refresh."));
  }, []);

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-20 text-slate-100">
      <section className="mx-auto max-w-3xl rounded-2xl border border-slate-700 bg-slate-900 p-8 shadow-2xl">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-400">MedTwinAI · Phase 1</p>
        <h1 className="mt-3 text-4xl font-bold">Platform foundation</h1>
        <p className="mt-4 text-slate-300">Next.js, FastAPI, and PostgreSQL are containerized and ready for the patient-management work in Phase 2.</p>
        <p className="mt-6 rounded-lg bg-slate-800 p-4 text-sm text-slate-200">{message}</p>
        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          {conditions.map((condition) => <div key={condition.id} className="rounded-lg border border-slate-700 p-4"><h2 className="font-semibold">{condition.name}</h2><p className="mt-1 text-sm text-slate-400">{condition.endpoint}</p></div>)}
        </div>
        <a className="mt-8 inline-block rounded-lg bg-cyan-400 px-4 py-2 font-semibold text-slate-950" href={`${apiUrl}/docs`} target="_blank">Open API documentation</a>
      </section>
    </main>
  );
}

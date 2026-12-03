"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { apiFetch, apiUrl } from "./workspace-session";

type Assessment = {
  medication_name: string;
  resolved_drug_name: string | null;
  drug_catalog_version: string;
  drug_coverage_status: "covered" | "partial" | "unsupported";
  combination_ingredients?: string[];
  ingredients_with_catalog_rules?: string[];
  combination_reference?: string | null;
  medication_risk_level: string | null;
  medication_risk_score: number | null;
  current_medications_considered: string[];
  conditions_considered: string[];
  interactions: { drug_a: string; drug_b: string; severity: string; clinical_effect: string; evidence_level: string }[];
  contraindications: { condition: string; type: string; reason: string }[];
  disclaimer: string;
  context_warnings?: string[];
  saved_record_context?: CheckContext | null;
  recorded_allergy_matches?: string[] | null;
  allergy_status?: "unknown" | "none_known" | "known" | null;
};

type CheckContext = {
  current_medications: string[];
  conditions: string[];
  age: number | null;
  missing: string[];
  recorded_allergies?: string[];
  allergy_status?: "unknown" | "none_known" | "known";
  allergy_records?: { substance: string; reactions: string[]; recorded_at: string; source: string; severity?: string | null }[];
  measurements: { name: string; value: number; unit: string; measured_at: string; recorded_at?: string | null; source?: string }[];
};

function ContextDetails({ context, onEdit }: { context: CheckContext; onEdit?: (index: number) => void }) {
  return (
    <div className="space-y-2 text-sm text-slate-300">
      <p>Current medications: {context.current_medications.join(", ") || "None recorded"}</p>
      <p>Conditions: {context.conditions.join(", ") || "None recorded"}</p>
      <p>Age: {context.age ?? "Not recorded"}</p>
      <p>Allergy status: {context.allergy_status === "none_known" ? "None known (explicitly recorded)" : context.allergy_status ?? "Unknown"}</p>
      {context.allergy_records?.length || context.recorded_allergies?.length ? (
        <ul aria-label="Recorded allergy reactions">
          {context.allergy_records?.map((record, index) => (
            <li key={`${record.substance}-${record.recorded_at}-${index}`}>
              {record.substance}{record.reactions.length ? ` · Reactions: ${record.reactions.join(", ")}` : " · No reaction recorded"}
              {" · "}<time dateTime={record.recorded_at}>{new Date(record.recorded_at).toLocaleString()}</time>
              {" · "}{record.source}
              {record.severity && <> · Severity {record.severity}</>}
              {!context.recorded_allergies?.includes(record.substance) && <> · Historical entry</>}
              {onEdit && <button type="button" className="ml-2 text-cyan-200 underline" onClick={() => onEdit(index)}>Edit {record.substance}</button>}
            </li>
          ))}
          {!context.allergy_records?.length && context.recorded_allergies?.join(", ")}
        </ul>
      ) : <p>Recorded allergy entries: None available in this record</p>}
      {context.missing.length > 0 && (
        <p className="text-amber-200">Missing from the saved record: {context.missing.join(", ")}.</p>
      )}
      {context.measurements.length > 0 && (
        <dl className="grid gap-2 sm:grid-cols-2">
          {context.measurements.map((measurement) => (
            <div key={measurement.name}>
              <dt>{measurement.name.replaceAll("_", " ")}</dt>
              <dd>{measurement.value} {measurement.unit} · <time dateTime={measurement.measured_at}>
                {new Date(measurement.measured_at).toLocaleString()}
              </time>
              {measurement.recorded_at && <> · Recorded <time dateTime={measurement.recorded_at}>
                {new Date(measurement.recorded_at).toLocaleString()}
              </time></>}
              {" · "}{measurement.source ?? "Unknown source"}</dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}

type SavedCheck = { check_id: string; saved_at: string; assessment: Assessment };

export default function MedicationCheck({ patientId, patientName, onSaved }: { patientId: string; patientName: string; onSaved: () => void }) {
  const historyUrl = `${apiUrl}/digital-twin/${encodeURIComponent(patientId)}/medications/checks`;
  const [name, setName] = useState("");
  const [result, setResult] = useState<Assessment | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [saveId, setSaveId] = useState<string | null>(null);
  const [history, setHistory] = useState<SavedCheck[]>([]);
  const [historyError, setHistoryError] = useState("");
  const [savedAt, setSavedAt] = useState("");
  const [context, setContext] = useState<CheckContext | null>(null);
  const [contextError, setContextError] = useState(false);
  const [contextRevision, setContextRevision] = useState(0);
  const request = useRef<AbortController | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [editError, setEditError] = useState("");
  const allergy = editing === null ? undefined : context?.allergy_records?.[editing];

  async function correctAllergy(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (editing === null || !allergy || busy) return;
    const fields = new FormData(event.currentTarget);
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setEditError("");
    try {
      const recorded = String(fields.get("recorded"));
      const response = await apiFetch(`${apiUrl}/digital-twin/${encodeURIComponent(patientId)}/allergy-records/${editing}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        signal: controller.signal,
        body: JSON.stringify({
          previous: allergy,
          reactions: String(fields.get("reactions")).split("\n"),
          severity: fields.get("severity"),
          recorded_at: recorded === new Date(allergy.recorded_at).toISOString().slice(0, 16) ? allergy.recorded_at : `${recorded}:00Z`,
          source: fields.get("source"),
        }),
      });
      if (!response.ok) throw new Error(response.status === 409 ? "This entry changed. Reload the patient record." : "Could not save the allergy correction.");
      setContext(await response.json());
      setEditing(null);
      setResult(null);
      setSaveId(null);
      setSavedAt("");
    } catch (failure) {
      if (!controller.signal.aborted) setEditError(failure instanceof Error ? failure.message : "Could not save the allergy correction.");
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  useEffect(() => {
    const controller = new AbortController();
    apiFetch(historyUrl, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error("History unavailable");
        const records: SavedCheck[] = await response.json();
        if (!controller.signal.aborted) {
          setHistory((current) => [...current, ...records.filter((item) => !current.some((saved) => saved.check_id === item.check_id))]);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setHistoryError("Saved medication checks could not be loaded.");
      });
    return () => {
      controller.abort();
      request.current?.abort();
    };
  }, [historyUrl]);

  useEffect(() => {
    const controller = new AbortController();
    setContextError(false);
    apiFetch(`${apiUrl}/digital-twin/${encodeURIComponent(patientId)}/medications/context`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error("Context unavailable");
        const record: CheckContext = await response.json();
        if (!controller.signal.aborted) setContext(record);
      })
      .catch(() => {
        if (!controller.signal.aborted) setContextError(true);
      });
    return () => controller.abort();
  }, [patientId, contextRevision]);

  async function check(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const medicationName = name.trim();
    if (!medicationName || busy || !context) return;
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError("");
    setResult(null);
    setSaveId(null);
    setSavedAt("");
    try {
      const response = await apiFetch(
        `${apiUrl}/digital-twin/${encodeURIComponent(patientId)}/medications/assess`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ medication_name: medicationName }),
          signal: controller.signal,
        },
      );
      if (!response.ok) throw new Error("Assessment unavailable");
      const assessment: Assessment = await response.json();
      if (!controller.signal.aborted) {
        setResult(assessment);
        if (assessment.saved_record_context) setContext(assessment.saved_record_context);
        if (assessment.resolved_drug_name || assessment.drug_coverage_status === "partial" || assessment.recorded_allergy_matches?.length) setSaveId(crypto.randomUUID());
      }
    } catch {
      if (!controller.signal.aborted) setError("The medication check failed. Try again.");
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  async function saveCheck() {
    if (!saveId || !result || busy) return;
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError("");
    try {
      const response = await apiFetch(historyUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ check_id: saveId, medication_name: result.medication_name }),
        signal: controller.signal,
      });
      if (!response.ok) throw new Error("Save unavailable");
      const saved: SavedCheck = await response.json();
      if (!controller.signal.aborted) {
        setHistory((records) => [saved, ...records.filter((item) => item.check_id !== saved.check_id)]);
        setResult(saved.assessment);
        if (saved.assessment.saved_record_context) setContext(saved.assessment.saved_record_context);
        setSavedAt(saved.saved_at);
        setSaveId(null);
        onSaved();
      }
    } catch {
      if (!controller.signal.aborted) setError("Could not save the medication check. Try again.");
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  const allergyMatches = result?.recorded_allergy_matches ?? [];
  const matchedReactions = result?.saved_record_context?.allergy_records
    ?.filter((record) => allergyMatches.some((match) => match.toLocaleLowerCase() === record.substance.toLocaleLowerCase()))
    .flatMap((record) => record.reactions) ?? [];

  return (
    <section aria-labelledby="medication-check-heading" className="space-y-4 rounded-2xl border border-slate-700 bg-slate-900 p-6">
      <div>
        <h2 id="medication-check-heading" className="text-xl font-semibold">Check a proposed medication</h2>
        <p className="mt-1 text-sm text-slate-300">Uses the saved demo record for {patientName}. This check leaves the medication list as it was.</p>
      </div>
      <div className="space-y-2 rounded-lg bg-slate-950 p-3">
        <h3 className="font-semibold">Saved patient context</h3>
        {context ? <ContextDetails context={context} onEdit={busy ? undefined : (index) => {
          setEditError("");
          setEditing(index);
        }} /> : contextError ? (
          <>
            <p role="alert" className="text-sm text-red-300">Could not load the saved patient context.</p>
            <button type="button" className="text-sm text-cyan-200 underline" onClick={() => setContextRevision((value) => value + 1)}>Retry</button>
          </>
        ) : <p className="text-sm text-slate-300">Loading saved patient context…</p>}
      </div>
      {allergy && (
        <form key={editing} onSubmit={correctAllergy} className="grid gap-3 rounded-lg border border-slate-600 p-3 text-sm">
          <h3 className="font-semibold">Correct {allergy.substance} entry</h3>
          <fieldset disabled={busy} className="grid gap-2">
            <label className="grid gap-1">Reactions (one per line)<textarea name="reactions" className="rounded bg-slate-950 p-2" defaultValue={allergy.reactions.join("\n")} /></label>
            <label className="grid gap-1">Recorded severity<input name="severity" maxLength={80} className="rounded bg-slate-950 p-2" defaultValue={allergy.severity ?? ""} /></label>
            <label className="grid gap-1">Recorded date and time (UTC)<input name="recorded" type="datetime-local" required className="rounded bg-slate-950 p-2" defaultValue={new Date(allergy.recorded_at).toISOString().slice(0, 16)} /></label>
            <label className="grid gap-1">Source<input name="source" required maxLength={120} className="rounded bg-slate-950 p-2" defaultValue={allergy.source} /></label>
          </fieldset>
          {editError && <p role="alert" className="text-red-300">{editError}</p>}
          <div className="flex gap-3">
            <button disabled={busy} className="rounded bg-cyan-400 px-3 py-2 text-slate-950">Save allergy correction</button>
            <button disabled={busy} type="button" onClick={() => setEditing(null)}>Cancel</button>
          </div>
        </form>
      )}
      <form onSubmit={check} className="flex flex-wrap items-end gap-3">
        <label className="grid flex-1 gap-1 text-sm">
          Medication name
          <input value={name} maxLength={100} disabled={busy} onChange={(event) => {
            setName(event.target.value);
            setResult(null);
            setSaveId(null);
            setSavedAt("");
            setError("");
          }} className="rounded-lg border border-slate-600 bg-slate-950 px-3 py-2" />
        </label>
        <button disabled={busy || !context || !name.trim()} className="rounded-lg bg-cyan-400 px-3 py-2 font-semibold text-slate-950 disabled:opacity-50">
          {busy ? "Checking…" : "Check medication"}
        </button>
      </form>
      {error && <p role="alert" className="text-sm text-red-300">{error}</p>}
      {result && (
        <div aria-live="polite" className="space-y-3 rounded-xl bg-slate-950 p-4 text-sm">
          {!!result.context_warnings?.length && (
            <ul aria-label="Chart safety warnings" className="list-disc space-y-1 pl-5 text-amber-200">
              {result.context_warnings.map((warning) => <li key={warning}>{warning}</li>)}
            </ul>
          )}
          {(result.recorded_allergy_matches != null || result.allergy_status != null) && (
            <div className={allergyMatches.length ? "rounded-lg border border-red-400/60 p-3 text-red-200" : "text-slate-300"}>
              <h3 className="font-semibold">Recorded allergy check</h3>
              {allergyMatches.length > 0 ? (
                <p role="alert">
                  Recorded allergy match: {allergyMatches.join(", ")}.
                  {matchedReactions.length ? ` Recorded reactions: ${matchedReactions.join(", ")}.` : ""}
                  {" "}Review this match before using the proposed medication.
                </p>
              ) : result.saved_record_context?.recorded_allergies?.length ? (
                <p>No exact drug or catalog alias matched the recorded entries in catalog {result.drug_catalog_version}.</p>
              ) : result.allergy_status === "none_known" ? (
                <p>No known allergies were explicitly recorded. This is not a guarantee of absence.</p>
              ) : (
                <p>Allergy status is unknown from this record.</p>
              )}
              <p className="mt-1">This check covers exact names and catalog aliases only. Drug classes and cross-reactivity need separate review.</p>
            </div>
          )}
          {result.resolved_drug_name || result.drug_coverage_status === "partial" ? (
            <>
              {result.drug_coverage_status === "partial" ? (
                <div className="space-y-1 text-amber-200">
                  <h3 className="font-semibold">{result.medication_name} · Partial catalog coverage</h3>
                  <p>Verified ingredients: {result.combination_ingredients?.join(", ")}</p>
                  <p>Ingredients with catalog rules: {result.ingredients_with_catalog_rules?.join(", ") || "None"}.</p>
                  <p>Combination-level assessment and risk score are unavailable. Catalog {result.drug_catalog_version}.</p>
                  {result.combination_reference && <a className="underline" href={result.combination_reference}>Product label</a>}
                </div>
              ) : (
                <>
                  <h3 className="font-semibold">{result.resolved_drug_name} · {result.medication_risk_level} prototype risk · catalog {result.drug_catalog_version}</h3>
                  <p>Risk score {result.medication_risk_score}/100</p>
                </>
              )}
              <p>Current medications considered: {result.current_medications_considered.join(", ") || "None recorded"}</p>
              <p>Conditions considered: {result.conditions_considered.join(", ") || "None recorded"}</p>
              {result.saved_record_context && (
                <details>
                  <summary className="cursor-pointer font-semibold">Context at assessment time</summary>
                  <ContextDetails context={result.saved_record_context} />
                </details>
              )}
              <div>
                <h4 className="font-semibold">Drug interactions</h4>
                {result.interactions.length ? <ul className="list-disc space-y-1 pl-5">{result.interactions.map((item) => (
                  <li key={JSON.stringify(item)}>
                    <span className="font-semibold">{item.drug_a} and {item.drug_b} ({item.severity}).</span> {item.clinical_effect}
                    {item.evidence_level && <span className="block text-slate-400">Catalog evidence level {item.evidence_level}</span>}
                  </li>
                ))}</ul> : <p>No interaction was flagged by the available catalog rules. Interaction safety remains undetermined.</p>}
              </div>
              <div>
                <h4 className="font-semibold">Contraindications</h4>
                {result.contraindications.length ? <ul className="list-disc space-y-1 pl-5">{result.contraindications.map((item) => (
                  <li key={JSON.stringify(item)}>{item.condition} ({item.type}). {item.reason}</li>
                ))}</ul> : <p>No contraindication was flagged by the available catalog rules. Medication safety remains undetermined.</p>}
              </div>
            </>
          ) : <p>This medication is unsupported by catalog {result.drug_catalog_version}. Interaction, contraindication, and risk assessment are unavailable. Ingredients of an unsupported combination product were not checked.</p>}
          <p className="text-amber-200">{result.disclaimer}</p>
          {saveId && <button type="button" disabled={busy} onClick={() => void saveCheck()}
            className="rounded-lg border border-slate-600 px-3 py-2 disabled:opacity-50">
            Recheck and save
          </button>}
          {savedAt && <p role="status">Saved on {new Date(savedAt).toLocaleString()}</p>}
        </div>
      )}
      <div className="space-y-2">
        <h3 className="font-semibold">Saved medication checks</h3>
        {historyError && <p role="alert" className="text-sm text-red-300">{historyError}</p>}
        {history.map((saved) => (
          <button key={saved.check_id} type="button" disabled={busy} onClick={() => {
            setName("");
            setResult(saved.assessment);
            setSaveId(null);
            setSavedAt(saved.saved_at);
            setError("");
          }} className="mr-2 rounded-lg border border-slate-600 px-3 py-2 text-sm disabled:opacity-50">
            {saved.assessment.resolved_drug_name ?? saved.assessment.medication_name}
            {saved.assessment.drug_coverage_status === "partial" && <span className="text-amber-200">{" · Partial coverage"}</span>}
            {!!saved.assessment.recorded_allergy_matches?.length && <span className="text-red-200">{" · Allergy match"}</span>}
            {" · "}{new Date(saved.saved_at).toLocaleString()}
          </button>
        ))}
      </div>
    </section>
  );
}

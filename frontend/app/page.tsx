"use client";

import { ChangeEvent, useEffect, useMemo, useState } from "react";

type Patient = {
  patient_id: string;
  display_name: string;
  age: number | null;
  sex: string | null;
  notes?: string | null;
  created_at?: string;
};

type MedicationEvent = {
  drug_name: string;
  dose?: string;
  route?: string;
  frequency?: string;
  event_type?: string;
  started_at?: string;
  stopped_at?: string;
  indication?: string;
};

type DigitalTwin = {
  patient: {
    patient_id: string;
    display_name: string;
    age: number | null;
    sex: string | null;
    primary_conditions: string[];
    allergies: string[];
    current_medications: MedicationEvent[];
    language?: string;
    timezone?: string;
    created_at?: string;
    updated_at?: string;
  };
  vital_signs: Array<{ vital_type: string; value: number; unit: string; measured_at: string; is_abnormal: boolean; notes?: string | null }>;
  clinical_events: Array<{ event_type: string; title: string; description: string; occurred_at: string; severity: string }>; 
  risk_trajectories: Record<string, Array<{ risk_score: number; risk_category: string; confidence: number; timestamp: string }>>;
  predictions_count: number;
  drug_safety_checks_count: number;
  last_updated: string;
};

type ClinicalSummary = {
  summary_id: string;
  patient_id: string;
  generated_at: string;
  overview: string;
  active_issues: string[];
  risk_summary: Record<string, string>;
  medication_review: string;
  monitoring_recommendations: string[];
  follow_up_actions: string[];
  model_version: string;
  confidence: number;
};

type MedicationRiskAssessment = {
  medication_name: string;
  resolved_drug_name: string | null;
  expected_outcome: string;
  expected_outcome_score: number;
  medication_risk_score: number;
  medication_risk_level: string;
  interaction_count: number;
  interactions: Array<{
    drug_a: string;
    drug_b: string;
    severity: string;
    mechanism: string;
    clinical_effect: string;
    management: string;
    evidence_level: string;
  }>;
  contraindications: Array<{
    drug: string;
    condition: string;
    type: string;
    reason: string;
    severity: string;
  }>;
  longitudinal_signals: Record<string, { latest?: number; previous?: number; change?: number; measured_at?: string }>;
  important_factors: string[];
  monitoring_recommendations: string[];
  recommendation: string;
  graph_explanation?: {
    graph_degree?: number;
    graph_neighbor_weight?: number;
    graph_path_strength?: number;
    graph_centrality?: number;
    direct_edges?: Array<{ co_prescribed: string; direct_edge_weight?: number; relationship?: string }>;
    graph_explanation?: string;
  };
  patient_id?: string | null;
  conditions_considered: string[];
  current_medications_considered: string[];
  disclaimer: string;
};

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const sampleCsv = `patient_id,display_name,age,sex,conditions,current_medications,lab_values,vital_signs,allergies,encounter_date
pt-1001,"A. Smith",68,female,"heart-disease;diabetes","metformin;lisinopril","egfr:52;glucose:118;potassium:4.9","systolic_bp:136;heart_rate:74","penicillin","2026-09-01T09:00:00Z"
pt-1002,"R. Lee",57,male,"heart-disease;ckd","warfarin;atorvastatin","egfr:44;inr:3.2;bilirubin:1.8","systolic_bp:142;heart_rate:81","none","2026-09-02T09:00:00Z"`;

export default function Home() {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<DigitalTwin | null>(null);
  const [clinicalSummary, setClinicalSummary] = useState<ClinicalSummary | null>(null);
  const [medicationRisks, setMedicationRisks] = useState<MedicationRiskAssessment[]>([]);
  const [importText, setImportText] = useState(sampleCsv);
  const [status, setStatus] = useState("Loading patient records...");

  const fetchMedicationAssessments = async (patientId: string, patientTimeline: DigitalTwin | null) => {
    if (!patientTimeline) {
      setMedicationRisks([]);
      return;
    }

    const meds = patientTimeline.patient.current_medications
      .filter((med) => med.drug_name && med.drug_name.trim().length > 0)
      .map((med) => med.drug_name);

    if (meds.length === 0) {
      setMedicationRisks([]);
      return;
    }

    try {
      const metricMap: Record<string, number> = {};
      patientTimeline.vital_signs.forEach((entry) => {
        if (Number.isFinite(entry.value)) {
          metricMap[entry.vital_type.toLowerCase()] = Number(entry.value);
        }
      });

      const results = await Promise.all(
        meds.map(async (medicationName) => {
          const payload = {
            medication_name: medicationName,
            patient_id: patientId,
            current_medications: meds,
            conditions: patientTimeline.patient.primary_conditions || [],
            labs: metricMap,
            vitals: metricMap,
            age: patientTimeline.patient.age ?? undefined,
            egfr: metricMap.egfr ?? metricMap["egfr_ml_min_1_73m2"] ?? undefined,
            hepatic_impairment: metricMap.bilirubin ? "mild" : undefined,
            weight_kg: undefined,
            previous_response: null,
          };

          const response = await fetch(`${apiUrl}/digital-twin/${patientId}/medications/assess`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          });

          if (!response.ok) {
            return null;
          }

          return (await response.json()) as MedicationRiskAssessment;
        })
      );

      setMedicationRisks(results.filter((item): item is MedicationRiskAssessment => Boolean(item)));
    } catch {
      setMedicationRisks([]);
    }
  };

  const fetchPatientDetails = async (patientId: string) => {
    const [detailResponse, summaryResponse] = await Promise.all([
      fetch(`${apiUrl}/digital-twin/${patientId}`),
      fetch(`${apiUrl}/digital-twin/${patientId}/summary`),
    ]);

    let detail: DigitalTwin | null = null;
    if (detailResponse.ok) {
      detail = await detailResponse.json();
      setTimeline(detail);
      await fetchMedicationAssessments(patientId, detail);
    } else {
      setTimeline(null);
      setMedicationRisks([]);
    }

    if (summaryResponse.ok) {
      const summary: ClinicalSummary = await summaryResponse.json();
      setClinicalSummary(summary);
    } else {
      setClinicalSummary(null);
    }
  };

  const fetchPatients = async () => {
    try {
      const response = await fetch(`${apiUrl}/patients`);
      if (!response.ok) {
        throw new Error("patients unavailable");
      }
      const items: Patient[] = await response.json();
      setPatients(items);
      if (items.length > 0) {
        const firstId = items[0].patient_id;
        setSelectedPatientId(firstId);
        setStatus(`Loaded ${items.length} patient record(s).`);
        await fetchPatientDetails(firstId);
      } else {
        setSelectedPatientId(null);
        setTimeline(null);
        setClinicalSummary(null);
        setStatus("No patient records found. Import an EHR batch to populate this dashboard.");
      }
    } catch {
      setStatus("Backend unavailable. Start the API server to load patient records.");
      setPatients([]);
      setTimeline(null);
      setClinicalSummary(null);
      setSelectedPatientId(null);
    }
  };

  useEffect(() => {
    fetchPatients();
  }, []);

  const handlePatientSelect = async (patientId: string) => {
    setSelectedPatientId(patientId);
    try {
      const [detailResponse, summaryResponse] = await Promise.all([
        fetch(`${apiUrl}/digital-twin/${patientId}`),
        fetch(`${apiUrl}/digital-twin/${patientId}/summary`),
      ]);

      if (!detailResponse.ok) throw new Error("timeline unavailable");
      const detail: DigitalTwin = await detailResponse.json();
      setTimeline(detail);
      await fetchMedicationAssessments(patientId, detail);

      if (summaryResponse.ok) {
        const summary: ClinicalSummary = await summaryResponse.json();
        setClinicalSummary(summary);
      } else {
        setClinicalSummary(null);
      }

      setStatus(`Loaded timeline for ${detail.patient.display_name}.`);
    } catch {
      setStatus("Unable to load selected patient timeline.");
      setMedicationRisks([]);
    }
  };

  const handleImport = async () => {
    try {
      const payloadText = importText.trim();
      const isJson = payloadText.startsWith("[") || payloadText.startsWith("{");
      const body = isJson ? JSON.stringify(JSON.parse(payloadText)) : JSON.stringify({ format: "csv", csv_text: payloadText });
      const response = await fetch(`${apiUrl}/ehr/import`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
      });
      if (!response.ok) {
        throw new Error("Import failed");
      }
      const result = await response.json();
      setStatus(`Imported ${result.ingested_records} patient record(s).`);
      await fetchPatients();
    } catch (error) {
      setStatus("Import failed; verify the CSV/JSON format matches the hospital intake schema.");
    }
  };

  const handleExportMedicationSummary = async () => {
    if (!selectedPatientId) {
      return;
    }

    try {
      const response = await fetch(`${apiUrl}/digital-twin/${selectedPatientId}/medication-summary/export`);
      if (!response.ok) {
        throw new Error("summary export failed");
      }

      const exportPayload = await response.json();
      const blob = new Blob([JSON.stringify(exportPayload, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `medication-summary-${selectedPatientId}.json`;
      anchor.click();
      URL.revokeObjectURL(url);
      setStatus(`Prepared medication summary export for ${selectedPatientId}.`);
    } catch {
      setStatus("Unable to export medication summary for the selected patient.");
    }
  };

  const riskEntries = useMemo(() => {
    if (!timeline && !clinicalSummary) return [] as Array<[string, number]>;
    const summary: Record<string, number> = {};

    if (clinicalSummary && clinicalSummary.risk_summary) {
      Object.entries(clinicalSummary.risk_summary).forEach(([label, category]) => {
        const numericWeight = category.toLowerCase().includes("very high") ? 0.9 : category.toLowerCase().includes("high") ? 0.75 : category.toLowerCase().includes("moderate") ? 0.5 : category.toLowerCase().includes("low") ? 0.25 : 0.15;
        summary[label] = Number(numericWeight);
      });
    }

    if (timeline) {
      Object.values(timeline.risk_trajectories || {}).forEach((points) => {
        const last = points[points.length - 1];
        if (last) summary[last.risk_category] = Number(last.risk_score || 0);
      });
    }

    return Object.entries(summary);
  }, [timeline, clinicalSummary]);

  return (
    <main className="min-h-screen bg-slate-950 px-5 py-8 text-slate-100">
      <div className="mx-auto max-w-7xl space-y-8">
        <header className="rounded-2xl border border-cyan-500/40 bg-slate-900 p-6 shadow-xl">
          <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.24em] text-cyan-400">MedTwinAI · EHR dashboard</p>
              <h1 className="mt-2 text-4xl font-bold">Medication risk review</h1>
            </div>
            <a className="inline-flex items-center rounded-lg bg-cyan-400 px-4 py-2 font-semibold text-slate-950" href={`${apiUrl}/docs`} target="_blank">Open API docs</a>
          </div>
        </header>

        <section className="grid gap-6 xl:grid-cols-[320px_1fr]">
          <aside className="rounded-2xl border border-slate-700 bg-slate-900 p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Patients</h2>
              <button onClick={fetchPatients} className="rounded-md border border-slate-600 px-2 py-1 text-xs text-slate-200">Refresh</button>
            </div>
            <div className="mt-4 space-y-2">
              {patients.length === 0 ? (
                <p className="rounded-lg border border-dashed border-slate-600 bg-slate-950 p-3 text-sm text-slate-400">No patient records loaded.</p>
              ) : (
                patients.map((patient) => (
                  <button
                    key={patient.patient_id}
                    onClick={() => handlePatientSelect(patient.patient_id)}
                    className={`w-full rounded-lg border p-3 text-left transition ${selectedPatientId === patient.patient_id ? "border-cyan-500 bg-slate-800" : "border-slate-700 bg-slate-950 hover:border-slate-500"}`}
                  >
                    <div className="font-semibold text-white">{patient.display_name}</div>
                    <div className="mt-1 text-xs text-slate-400">{patient.age ?? "unknown"}y · {patient.sex ?? "not recorded"}</div>
                  </button>
                ))
              )}
            </div>

            <div className="mt-6 rounded-xl border border-slate-700 bg-slate-950 p-3">
              <h3 className="text-sm font-semibold text-cyan-300">Import EHR batch</h3>
              <textarea
                value={importText}
                onChange={(event: ChangeEvent<HTMLTextAreaElement>) => setImportText(event.target.value)}
                className="mt-3 h-40 w-full rounded-lg border border-slate-700 bg-slate-900 p-2 text-xs text-slate-200 outline-none focus:border-cyan-500"
              />
              <button onClick={handleImport} className="mt-3 w-full rounded-lg bg-cyan-400 px-3 py-2 font-semibold text-slate-950">Import records</button>
            </div>
          </aside>

          <section className="space-y-6">
            <div className="rounded-2xl border border-slate-700 bg-slate-900 p-6">
              <div className="flex items-center justify-between gap-3">
                <h2 className="text-xl font-semibold">Selected patient</h2>
                <div className="flex items-center gap-2">
                  <button onClick={handleExportMedicationSummary} className="rounded-lg border border-cyan-500/50 bg-cyan-500/10 px-3 py-2 text-xs font-semibold uppercase tracking-[0.12em] text-cyan-200">Export summary</button>
                  <span className="rounded-full border border-amber-400/50 bg-amber-500/10 px-2 py-1 text-xs uppercase tracking-[0.12em] text-amber-200">Clinician review</span>
                </div>
              </div>

              {timeline ? (
                <>
                  <div className="mt-4 grid gap-3 md:grid-cols-4">
                    <div className="rounded-lg bg-slate-950 p-3"><div className="text-xs text-slate-400">Name</div><div className="mt-1 font-semibold text-white">{timeline.patient.display_name}</div></div>
                    <div className="rounded-lg bg-slate-950 p-3"><div className="text-xs text-slate-400">Age / sex</div><div className="mt-1 font-semibold text-white">{timeline.patient.age ?? "unknown"} / {timeline.patient.sex ?? "not_recorded"}</div></div>
                    <div className="rounded-lg bg-slate-950 p-3"><div className="text-xs text-slate-400">Conditions</div><div className="mt-1 font-semibold text-white">{timeline.patient.primary_conditions.length ? timeline.patient.primary_conditions.join(", ") : "None listed"}</div></div>
                    <div className="rounded-lg bg-slate-950 p-3"><div className="text-xs text-slate-400">Active meds</div><div className="mt-1 font-semibold text-white">{timeline.patient.current_medications.length ? timeline.patient.current_medications.map((med) => med.drug_name).join(", ") : "None"}</div></div>
                  </div>

                  <div className="mt-6 grid gap-6 lg:grid-cols-2">
                    <div className="rounded-xl border border-slate-700 bg-slate-950 p-4">
                      <h3 className="font-semibold text-cyan-300">Medication risk summary</h3>
                      {clinicalSummary ? (
                        <div className="mt-3 space-y-3 text-sm text-slate-200">
                          <p className="rounded bg-slate-800 p-3 text-slate-100">{clinicalSummary.overview}</p>
                          <div>
                            <div className="mb-1 text-xs uppercase tracking-[0.12em] text-slate-400">Risk by area</div>
                            <div className="space-y-2">
                              {Object.entries(clinicalSummary.risk_summary || {}).map(([label, category]) => (
                                <div key={label} className="flex items-center justify-between rounded bg-slate-800 px-2 py-2">
                                  <span>{label}</span>
                                  <span className={`rounded-full px-2 py-1 text-[10px] font-semibold uppercase ${category.toLowerCase().includes('high') ? 'bg-red-500/15 text-red-300' : category.toLowerCase().includes('moderate') ? 'bg-amber-500/15 text-amber-300' : 'bg-emerald-500/15 text-emerald-300'}`}>
                                    {category}
                                  </span>
                                </div>
                              ))}
                            </div>
                          </div>
                          <div>
                            <div className="mb-1 text-xs uppercase tracking-[0.12em] text-slate-400">Medication review</div>
                            <p className="rounded bg-slate-800 p-3 text-slate-100">{clinicalSummary.medication_review}</p>
                          </div>
                        </div>
                      ) : (
                        <ul className="mt-3 space-y-2 text-sm text-slate-200">
                          <li>Predictions: {timeline.predictions_count}</li>
                          <li>Drug safety checks: {timeline.drug_safety_checks_count}</li>
                          <li>Recent vitals: {timeline.vital_signs.length}</li>
                          <li>Clinical events: {timeline.clinical_events.length}</li>
                        </ul>
                      )}
                    </div>
                    <div className="rounded-xl border border-slate-700 bg-slate-950 p-4">
                      <h3 className="font-semibold text-cyan-300">Risk trajectory</h3>
                      {riskEntries.length === 0 ? (
                        <p className="mt-3 text-sm text-slate-400">No risk trajectory recorded yet.</p>
                      ) : (
                        <ul className="mt-3 space-y-2 text-sm text-slate-200">
                          {riskEntries.map(([label, score]) => (
                            <li key={label} className="flex items-center justify-between rounded bg-slate-800 px-2 py-2">
                              <span>{label}</span>
                              <span className="font-semibold text-cyan-300">{Number(score).toFixed(2)}</span>
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  </div>

                  {clinicalSummary && (
                    <div className="mt-6 grid gap-6 lg:grid-cols-2">
                      <div className="rounded-xl border border-slate-700 bg-slate-950 p-4">
                        <h3 className="font-semibold text-cyan-300">Monitoring recommendations</h3>
                        <ul className="mt-3 space-y-2 text-sm text-slate-200">
                          {(clinicalSummary.monitoring_recommendations || []).map((item, index) => (
                            <li key={`${item}-${index}`} className="rounded bg-slate-800 px-2 py-2">{item}</li>
                          ))}
                        </ul>
                      </div>
                      <div className="rounded-xl border border-slate-700 bg-slate-950 p-4">
                        <h3 className="font-semibold text-cyan-300">Follow-up actions</h3>
                        <ul className="mt-3 space-y-2 text-sm text-slate-200">
                          {(clinicalSummary.follow_up_actions || []).map((item, index) => (
                            <li key={`${item}-${index}`} className="rounded bg-slate-800 px-2 py-2">{item}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}

                  {medicationRisks.length > 0 && (
                    <div className="mt-6 rounded-2xl border border-slate-700 bg-slate-900 p-6">
                      <div className="flex items-center justify-between gap-3">
                        <h3 className="text-xl font-semibold text-cyan-300">Medication-level risk review</h3>
                        <span className="rounded-full border border-emerald-400/40 bg-emerald-500/10 px-2 py-1 text-[10px] uppercase tracking-[0.12em] text-emerald-200">Model + vetted rules</span>
                      </div>

                      <div className="mt-4 space-y-4">
                        {medicationRisks.map((medication, idx) => {
                          const severityTone = medication.medication_risk_level.toLowerCase().includes("high")
                            ? "bg-red-500/15 text-red-200 border-red-400/40"
                            : medication.medication_risk_level.toLowerCase().includes("moderate")
                              ? "bg-amber-500/15 text-amber-200 border-amber-400/40"
                              : "bg-emerald-500/15 text-emerald-200 border-emerald-400/40";

                          const signalEntries = Object.entries(medication.longitudinal_signals || {}).slice(0, 3);

                          return (
                            <div key={`${medication.medication_name}-${idx}`} className="rounded-xl border border-slate-700 bg-slate-950 p-4">
                              <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                                <div>
                                  <div className="text-lg font-semibold text-white">{medication.resolved_drug_name || medication.medication_name}</div>
                                  <div className="mt-1 text-xs text-slate-400">Expected outcome: {medication.expected_outcome}</div>
                                </div>
                                <div className="flex items-center gap-2">
                                  <span className={`rounded-full border px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] ${severityTone}`}>
                                    {medication.medication_risk_level}
                                  </span>
                                  <span className="rounded-full border border-cyan-400/40 bg-cyan-500/10 px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-cyan-200">
                                    Risk {medication.medication_risk_score}/100
                                  </span>
                                </div>
                              </div>

                              <div className="mt-4 grid gap-3 md:grid-cols-4">
                                <div className="rounded-lg bg-slate-900 p-3">
                                  <div className="text-[10px] uppercase tracking-[0.12em] text-slate-400">ADR risk</div>
                                  <div className="mt-1 font-semibold text-white">{medication.medication_risk_level}</div>
                                </div>
                                <div className="rounded-lg bg-slate-900 p-3">
                                  <div className="text-[10px] uppercase tracking-[0.12em] text-slate-400">DDI risk</div>
                                  <div className="mt-1 font-semibold text-white">{medication.interaction_count > 0 ? medication.interactions[0]?.severity || "present" : "none"}</div>
                                </div>
                                <div className="rounded-lg bg-slate-900 p-3">
                                  <div className="text-[10px] uppercase tracking-[0.12em] text-slate-400">Outcome</div>
                                  <div className="mt-1 font-semibold text-white">{medication.expected_outcome}</div>
                                </div>
                                <div className="rounded-lg bg-slate-900 p-3">
                                  <div className="text-[10px] uppercase tracking-[0.12em] text-slate-400">Safety note</div>
                                  <div className="mt-1 font-semibold text-white">{medication.disclaimer}</div>
                                </div>
                              </div>

                              <div className="mt-4 grid gap-4 lg:grid-cols-2">
                                <div>
                                  <div className="mb-2 text-xs uppercase tracking-[0.12em] text-slate-400">Patient-specific risk drivers</div>
                                  <ul className="space-y-2 text-sm text-slate-200">
                                    {(medication.important_factors || []).slice(0, 4).map((factor, factorIdx) => (
                                      <li key={`${factor}-${factorIdx}`} className="rounded bg-slate-800 px-2 py-2">{factor}</li>
                                    ))}
                                  </ul>
                                </div>

                                <div>
                                  <div className="mb-2 text-xs uppercase tracking-[0.12em] text-slate-400">Relevant lab / vital context</div>
                                  <ul className="space-y-2 text-sm text-slate-200">
                                    {signalEntries.length > 0 ? (
                                      signalEntries.map(([signalName, signalValue]) => (
                                        <li key={`${signalName}-${idx}`} className="flex items-center justify-between rounded bg-slate-800 px-2 py-2">
                                          <span>{signalName}</span>
                                          <span className="font-semibold text-cyan-300">{signalValue.latest ?? signalValue.change ?? "n/a"}</span>
                                        </li>
                                      ))
                                    ) : (
                                      <li className="rounded bg-slate-800 px-2 py-2">No longitudinal signals available for this medication.</li>
                                    )}
                                  </ul>
                                </div>
                              </div>

                              {medication.graph_explanation && (
                                <div className="mt-4 rounded-xl border border-cyan-500/30 bg-slate-900 p-4">
                                  <div className="flex items-center justify-between gap-3">
                                    <div className="text-xs uppercase tracking-[0.12em] text-cyan-300">Graph-based DDI explanation</div>
                                    <div className="rounded-full border border-cyan-400/40 bg-cyan-500/10 px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-cyan-200">
                                      degree {medication.graph_explanation.graph_degree ?? 0}
                                    </div>
                                  </div>
                                  <p className="mt-3 text-sm text-slate-200">{medication.graph_explanation.graph_explanation}</p>
                                  <div className="mt-3 grid gap-2 md:grid-cols-3 text-sm text-slate-200">
                                    <div className="rounded bg-slate-800 px-2 py-2">Path strength: <span className="font-semibold text-cyan-300">{(medication.graph_explanation.graph_path_strength ?? 0).toFixed(2)}</span></div>
                                    <div className="rounded bg-slate-800 px-2 py-2">Neighbor weight: <span className="font-semibold text-cyan-300">{(medication.graph_explanation.graph_neighbor_weight ?? 0).toFixed(2)}</span></div>
                                    <div className="rounded bg-slate-800 px-2 py-2">Centrality: <span className="font-semibold text-cyan-300">{(medication.graph_explanation.graph_centrality ?? 0).toFixed(2)}</span></div>
                                  </div>
                                  {medication.graph_explanation.direct_edges && medication.graph_explanation.direct_edges.length > 0 && (
                                    <ul className="mt-3 space-y-2 text-sm text-slate-200">
                                      {medication.graph_explanation.direct_edges.slice(0, 3).map((edge, edgeIdx) => (
                                        <li key={`${edge.co_prescribed}-${edgeIdx}`} className="rounded bg-slate-800 px-2 py-2">
                                          {edge.co_prescribed}: direct edge weight {edge.direct_edge_weight?.toFixed(2) ?? "n/a"} · {edge.relationship}
                                        </li>
                                      ))}
                                    </ul>
                                  )}
                                </div>
                              )}

                              {medication.monitoring_recommendations.length > 0 && (
                                <div className="mt-4">
                                  <div className="mb-2 text-xs uppercase tracking-[0.12em] text-slate-400">Clinician-safe monitoring</div>
                                  <ul className="space-y-2 text-sm text-slate-200">
                                    {medication.monitoring_recommendations.slice(0, 3).map((note, noteIdx) => (
                                      <li key={`${note}-${noteIdx}`} className="rounded bg-slate-800 px-2 py-2">{note}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}

                              {medication.interactions.length > 0 && (
                                <div className="mt-4">
                                  <div className="mb-2 text-xs uppercase tracking-[0.12em] text-slate-400">Interaction findings</div>
                                  <ul className="space-y-2 text-sm text-slate-200">
                                    {medication.interactions.slice(0, 2).map((interaction, interactionIdx) => (
                                      <li key={`${interaction.drug_a}-${interaction.drug_b}-${interactionIdx}`} className="rounded bg-slate-800 px-2 py-2">
                                        {interaction.drug_a} + {interaction.drug_b}: <span className="font-semibold text-amber-300">{interaction.severity}</span> · {interaction.clinical_effect}
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}

                              <div className="mt-4 rounded bg-slate-800 p-3 text-sm text-slate-200">
                                <span className="font-semibold text-cyan-300">Clinician-safe explanation:</span> {medication.recommendation}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <p className="mt-6 rounded-lg border border-dashed border-slate-600 bg-slate-950 p-4 text-sm text-slate-400">No patient selected. Import patient data to populate the timeline.</p>
              )}
            </div>

            {timeline && (
              <>
                <div className="grid gap-6 lg:grid-cols-2">
                  <div className="rounded-2xl border border-slate-700 bg-slate-900 p-6">
                    <h3 className="text-xl font-semibold">Latest vitals</h3>
                    <div className="mt-4 space-y-2 text-sm text-slate-200">
                      {timeline.vital_signs.length === 0 ? (
                        <p className="text-slate-400">No vitals available.</p>
                      ) : (
                        timeline.vital_signs.slice(-6).map((vital, idx) => (
                          <div key={`${vital.vital_type}-${idx}`} className="flex items-center justify-between rounded-lg bg-slate-950 px-3 py-2">
                            <span>{vital.vital_type}</span>
                            <span className="font-semibold text-cyan-300">{vital.value} {vital.unit}</span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>

                  <div className="rounded-2xl border border-slate-700 bg-slate-900 p-6">
                    <h3 className="text-xl font-semibold">Medication list</h3>
                    <div className="mt-4 space-y-2 text-sm text-slate-200">
                      {timeline.patient.current_medications.length === 0 ? (
                        <p className="text-slate-400">No active medications recorded.</p>
                      ) : (
                        timeline.patient.current_medications.map((med, idx) => (
                          <div key={`${med.drug_name}-${idx}`} className="rounded-lg bg-slate-950 px-3 py-2">
                            <div className="font-semibold text-white">{med.drug_name}</div>
                            <div className="text-xs text-slate-400">{med.dose ?? "Unknown dose"} · {med.route ?? "oral"} · {med.frequency ?? "daily"}</div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-700 bg-slate-900 p-6">
                  <h3 className="text-xl font-semibold">Recent clinical events</h3>
                  <div className="mt-4 space-y-2 text-sm text-slate-200">
                    {timeline.clinical_events.length === 0 ? (
                      <p className="text-slate-400">No clinical events available.</p>
                    ) : (
                      timeline.clinical_events.slice(-6).reverse().map((event, idx) => (
                        <div key={`${event.title}-${idx}`} className="rounded-lg bg-slate-950 px-3 py-2">
                          <div className="flex items-center justify-between gap-3">
                            <span className="font-semibold text-white">{event.title}</span>
                            <span className="rounded border border-slate-600 px-2 py-1 text-[10px] uppercase text-slate-300">{event.severity}</span>
                          </div>
                          <div className="mt-1 text-xs text-slate-400">{event.event_type} · {new Date(event.occurred_at).toLocaleString()}</div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              </>
            )}
          </section>
        </section>

        <div className="rounded-2xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm text-slate-300">{status}</div>
      </div>
    </main>
  );
}

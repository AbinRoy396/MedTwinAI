"use client";

import { ChangeEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import PatientPredictionDemo from "./heart-risk-demo";
import MedicationCheck from "./medication-check";
import SafetyReport from "./safety-report";
import ResearchEvidence from "./research-evidence";
import TwinSimulator from "./twin-simulator";
import EcgPanel from "./ecg-panel";
import MedicationScreen from "./medication-screen";
import ResearchBenchmarks from "./research-benchmarks";
import PatientActivity from "./patient-activity";
import MeasurementHistory, { type TwinMeasurement } from "./measurement-history";
import WorkspaceSession, { apiFetch, apiUrl, WorkspaceUser } from "./workspace-session";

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
  vital_signs: TwinMeasurement[];
  clinical_events: Array<{ event_type: string; title: string; description: string; occurred_at: string; severity: string }>; 
  risk_trajectories: Record<string, Array<{ risk_score: number | null; risk_category: string; confidence: number; timestamp: string }>>;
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

const sampleCsv = `patient_id,display_name,age,sex,conditions,current_medications,lab_values,vital_signs,allergies,encounter_date
pt-1001,"A. Smith",68,female,"heart-disease;diabetes","metformin;lisinopril","egfr:52;glucose:118;potassium:4.9","systolic_bp:136;heart_rate:74","penicillin","2026-09-01T09:00:00Z"
pt-1002,"R. Lee",57,male,"heart-disease;ckd","warfarin;atorvastatin","egfr:44;inr:3.2;bilirubin:1.8","systolic_bp:142;heart_rate:81","none","2026-09-02T09:00:00Z"`;

export default function Home() {
  return <WorkspaceSession>{(user, signOut) => user?.role === "patient" || user?.role === "doctor"
    ? <OwnedDashboard doctor={user.role === "doctor"} signOut={signOut}/>
    : <Dashboard user={user} signOut={signOut} />}</WorkspaceSession>;
}

function ReviewNavigation() {
  function jump(id:string) {
    const panel=document.getElementById("review-"+id);
    if(panel instanceof HTMLDetailsElement){
      panel.open=true;
      panel.querySelector("summary")?.focus();
      panel.scrollIntoView({block:"start"});
    }
  }
  return <nav aria-label="Patient research tools" className="flex flex-wrap gap-2 rounded-xl border border-slate-700 bg-slate-900 p-3 print:hidden">
    {Object.entries({trends:"Review trends",waveform:"Inspect waveform",medicines:"Check medicines"}).map(([id,name])=>
      <button key={id} aria-controls={"review-"+id} onClick={()=>jump(id)}
        className="rounded-lg border border-teal-600 px-3 py-2 font-medium text-teal-100 hover:bg-teal-950">{name}</button>)}
  </nav>;
}

function OwnedDashboard({doctor,signOut}:{doctor:boolean;signOut:()=>Promise<void>}) {
  const [patients,setPatients]=useState<{patient_id:string;patient_name:string}[]>([]);
  const [id,setId]=useState("");
  const [message,setMessage]=useState("Loading records…");
  useEffect(()=>{
    const controller=new AbortController();
    apiFetch(apiUrl+(doctor?"/v2/doctors/grants":"/v2/me/profile"),{signal:controller.signal}).then(async response=>{
      if(!response.ok)throw Error();
      const data=await response.json();
      const rows=doctor ? data.filter((g:{status:string;scopes:string[]})=>g.status==="active"&&g.scopes.includes("records:read"))
        : [{patient_id:data.patient_id,patient_name:data.profile.display_name+" · "+(data.profile.age??"Age unavailable")}];
      setPatients(rows);setId(rows[0]?.patient_id||"");setMessage("No active records available.");
    }).catch(()=>setMessage("Records unavailable. Check your session and access."));
    return ()=>controller.abort();
  },[doctor]);
  return <main className="min-h-screen bg-slate-950 p-4 text-white"><div className="mx-auto max-w-5xl space-y-4">
    <header className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-700 bg-slate-900 p-5"><h1 className="text-2xl font-semibold">MedTwinAI · {doctor?"Clinician":"Patient"}</h1>
      <button className="underline" onClick={signOut}>Sign out</button></header>
    <p className="border-l-4 border-amber-300 pl-3 text-sm text-amber-100">Research workspace. Automated ECG diagnosis and combined medication predictions are withheld.</p>
    {doctor && <ResearchEvidence/>}
    {patients.map(p=><button key={p.patient_id} className="mr-2 rounded-lg border border-cyan-600 p-2" onClick={()=>setId(p.patient_id)}>{p.patient_name}</button>)}
    {id && doctor && <ReviewNavigation/>}
    {id && doctor && <TwinSimulator key={"sim-"+id} patientId={id} name={patients.find(p=>p.patient_id===id)?.patient_name}/>}
    {id && doctor && <EcgPanel key={"ecg-"+id} patientId={id} name={patients.find(p=>p.patient_id===id)?.patient_name}/>}
    {id && doctor && <MedicationScreen key={"med14-"+id} patientId={id} name={patients.find(p=>p.patient_id===id)?.patient_name}/>}
    {id?<SafetyReport key={id} patientId={id} clinician={doctor}/>:<p>{message}</p>}
  </div></main>;
}

function Dashboard({ user, signOut }: { user: WorkspaceUser | null; signOut: () => Promise<void> }) {
  const canReview = user?.role !== "researcher";
  const canImport = !user || user.role === "administrator";
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<DigitalTwin | null>(null);
  const [clinicalSummary, setClinicalSummary] = useState<ClinicalSummary | null>(null);
  const [medicationRisks, setMedicationRisks] = useState<MedicationRiskAssessment[]>([]);
  const [importText, setImportText] = useState(sampleCsv);
  const [status, setStatus] = useState("Loading patient records...");
  const patientRequest = useRef<AbortController | null>(null);
  const [activityRevision, setActivityRevision] = useState(0);
  const refreshActivity = () => setActivityRevision((revision) => revision + 1);

  const fetchMedicationAssessments = useCallback(async (patientId: string, patientTimeline: DigitalTwin, signal: AbortSignal) => {
    if (!canReview) {
      return [];
    }

    const meds = patientTimeline.patient.current_medications
      .filter((med) => !med.stopped_at && med.drug_name?.trim())
      .map((med) => med.drug_name);

    try {
      const results = await Promise.all(
        meds.map(async (medicationName) => {
          const response = await apiFetch(`${apiUrl}/digital-twin/${encodeURIComponent(patientId)}/medications/assess`, {
            signal,
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ medication_name: medicationName }),
          });

          if (!response.ok) {
            return null;
          }

          return (await response.json()) as MedicationRiskAssessment;
        })
      );

      return results.filter((item): item is MedicationRiskAssessment => Boolean(item));
    } catch {
      return [];
    }
  }, [canReview]);

  const handlePatientSelect = useCallback(async (patientId: string) => {
    patientRequest.current?.abort();
    const controller = new AbortController();
    patientRequest.current = controller;
    const { signal } = controller;
    setSelectedPatientId(patientId);
    setTimeline(null);
    setClinicalSummary(null);
    setMedicationRisks([]);
    setStatus("Loading patient timeline...");
    try {
      const patientUrl = `${apiUrl}/digital-twin/${encodeURIComponent(patientId)}`;
      const [detailResponse, summaryResponse] = await Promise.all([
        apiFetch(patientUrl, { signal }),
        apiFetch(`${patientUrl}/summary`, { signal }),
      ]);

      if (!detailResponse.ok) throw new Error("timeline unavailable");
      const detail: DigitalTwin = await detailResponse.json();
      const summary: ClinicalSummary | null = summaryResponse.ok ? await summaryResponse.json() : null;
      if (signal.aborted) return;
      setTimeline(detail);
      setClinicalSummary(summary);
      setStatus(`Loaded timeline for ${detail.patient.display_name}.`);
      const assessments = await fetchMedicationAssessments(patientId, detail, signal);
      if (!signal.aborted) setMedicationRisks(assessments);
    } catch {
      if (!signal.aborted) setStatus("Unable to load selected patient timeline.");
    }
  }, [fetchMedicationAssessments]);

  const fetchPatients = useCallback(async () => {
    try {
      const response = await apiFetch(`${apiUrl}/patients`);
      if (!response.ok) {
        throw new Error("patients unavailable");
      }
      const items: Patient[] = await response.json();
      setPatients(items);
      if (items.length > 0) {
        await handlePatientSelect(items[0].patient_id);
      } else {
        patientRequest.current?.abort();
        setSelectedPatientId(null);
        setTimeline(null);
        setClinicalSummary(null);
        setMedicationRisks([]);
        setStatus(canImport ? "Import a demo EHR batch to populate this dashboard." : "No patients are available to this account.");
      }
    } catch {
      patientRequest.current?.abort();
      setStatus("Backend unavailable. Start the API server to load patient records.");
      setPatients([]);
      setTimeline(null);
      setClinicalSummary(null);
      setMedicationRisks([]);
      setSelectedPatientId(null);
    }
  }, [canImport, handlePatientSelect]);

  useEffect(() => {
    fetchPatients();
    return () => patientRequest.current?.abort();
  }, [fetchPatients]);

  const handleImport = async () => {
    try {
      const payloadText = importText.trim();
      const isJson = payloadText.startsWith("[") || payloadText.startsWith("{");
      const body = isJson ? JSON.stringify(JSON.parse(payloadText)) : JSON.stringify({ format: "csv", csv_text: payloadText });
      const response = await apiFetch(`${apiUrl}/ehr/import`, {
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

  const exportPatientRecord = async (kind: "medication-summary" | "digital-twin") => {
    if (!selectedPatientId) {
      return;
    }
    const patientId = selectedPatientId;
    const route = kind === "medication-summary" ? "/medication-summary/export" : "/export";
    const label = kind === "medication-summary" ? "medication summary" : "digital twin";

    try {
      const response = await apiFetch(`${apiUrl}/digital-twin/${encodeURIComponent(patientId)}${route}`);
      if (!response.ok) {
        throw new Error("summary export failed");
      }

      const exportPayload = await response.json();
      const blob = new Blob([JSON.stringify(exportPayload, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `${kind}-${patientId}.json`;
      anchor.click();
      URL.revokeObjectURL(url);
      setStatus(`Prepared ${label} export for ${patientId}.`);
    } catch {
      setStatus(`Unable to export the ${label} for the selected patient.`);
    }
  };

  const riskEntries = useMemo(() => {
    return Object.entries(timeline?.risk_trajectories ?? {}).flatMap(([condition, points]) => {
      const last = points.at(-1);
      return last ? [[condition, last.risk_category]] : [];
    });
  }, [timeline]);

  return (
    <main className="min-h-screen bg-slate-950 px-5 py-8 text-slate-100">
      <div className="mx-auto max-w-7xl space-y-8">
        <header className="rounded-2xl border border-cyan-500/40 bg-slate-900 p-6 shadow-xl">
          <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.24em] text-cyan-400">MedTwinAI · EHR dashboard</p>
              <h1 className="mt-2 text-4xl font-bold">Patient digital twin</h1>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              {user && (
                <button type="button" onClick={signOut} className="rounded-lg border border-slate-600 px-4 py-2">
                  Sign out of {user.username}
                </button>
              )}
              <a className="inline-flex items-center rounded-lg bg-cyan-400 px-4 py-2 font-semibold text-slate-950" href={`${apiUrl}/docs`} target="_blank">Open API docs</a>
            </div>
          </div>
        </header>
        <ResearchEvidence/>

        <section className="grid gap-6 xl:grid-cols-[320px_1fr]">
          <aside className="rounded-2xl border border-slate-700 bg-slate-900 p-5 print:hidden">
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

            {canImport && <div className="mt-6 rounded-xl border border-slate-700 bg-slate-950 p-3">
              <h3 className="text-sm font-semibold text-cyan-300">Import demo EHR batch</h3>
              <p className="mt-1 text-xs text-slate-400">Use sample or synthetic patient data.</p>
              <textarea
                aria-label="Demo patient CSV"
                value={importText}
                onChange={(event: ChangeEvent<HTMLTextAreaElement>) => setImportText(event.target.value)}
                className="mt-3 h-40 w-full rounded-lg border border-slate-700 bg-slate-900 p-2 text-xs text-slate-200 outline-none focus:border-cyan-500"
              />
              <button onClick={handleImport} className="mt-3 w-full rounded-lg bg-cyan-400 px-3 py-2 font-semibold text-slate-950">Import records</button>
            </div>}
          </aside>

          <section className="min-w-0 space-y-6">
            {user?.role==="clinician_reviewer" && selectedPatientId && <ReviewNavigation/>}
            {user?.role==="clinician_reviewer" && selectedPatientId &&
              <EcgPanel key={"ecg-"+selectedPatientId} patientId={selectedPatientId} name={patients.find(p=>p.patient_id===selectedPatientId)?.display_name}/>}
            {user?.role==="clinician_reviewer" && selectedPatientId &&
              <MedicationScreen key={"med14-"+selectedPatientId} patientId={selectedPatientId} name={patients.find(p=>p.patient_id===selectedPatientId)?.display_name}/>}
            {user?.role==="clinician_reviewer" && selectedPatientId &&
              <ResearchBenchmarks key={"research-"+selectedPatientId} patientId={selectedPatientId} name={patients.find(p=>p.patient_id===selectedPatientId)?.display_name}/>}
            {user?.role==="clinician_reviewer" && selectedPatientId &&
              <TwinSimulator key={"sim-"+selectedPatientId} patientId={selectedPatientId} name={patients.find(p=>p.patient_id===selectedPatientId)?.display_name}/>}
            {user?.role==="clinician_reviewer" && selectedPatientId?.startsWith("safety-") ? <>
              <SafetyReport key={selectedPatientId+"-"+activityRevision} patientId={selectedPatientId} clinician/>
              <div className="print:hidden"><PatientPredictionDemo key={selectedPatientId} patientId={selectedPatientId}
                canReview={canReview} onSaved={refreshActivity}/></div>
            </> : <>
            {selectedPatientId && <PatientActivity key={`activity-${selectedPatientId}`} patientId={selectedPatientId} revision={activityRevision} />}
            {canReview && timeline && timeline.patient.patient_id === selectedPatientId && (
              <MedicationCheck key={`medication-${timeline.patient.patient_id}`}
                patientId={timeline.patient.patient_id} patientName={timeline.patient.display_name} onSaved={refreshActivity} />
            )}
            {selectedPatientId && (
              <PatientPredictionDemo key={selectedPatientId} patientId={selectedPatientId} canReview={canReview} onSaved={refreshActivity} />
            )}
            <div className="rounded-2xl border border-slate-700 bg-slate-900 p-6">
              <div className="flex items-center justify-between gap-3">
                <h2 className="text-xl font-semibold">Selected patient</h2>
                <div className="flex items-center gap-2">
                  {canReview && <button type="button" disabled={!timeline} onClick={() => void exportPatientRecord("medication-summary")} className="rounded-lg border border-cyan-500/50 bg-cyan-500/10 px-3 py-2 text-xs font-semibold uppercase tracking-[0.12em] text-cyan-200 disabled:opacity-50">Export summary</button>}
                  {canReview && <button type="button" disabled={!timeline} onClick={() => void exportPatientRecord("digital-twin")} className="rounded-lg border border-cyan-500/50 bg-cyan-500/10 px-3 py-2 text-xs font-semibold uppercase tracking-[0.12em] text-cyan-200 disabled:opacity-50">Export twin</button>}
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
                          <li>Recorded measurements: {timeline.vital_signs.length}</li>
                          <li>Clinical events: {timeline.clinical_events.length}</li>
                        </ul>
                      )}
                    </div>
                    <div className="rounded-xl border border-slate-700 bg-slate-950 p-4">
                      <h3 className="font-semibold text-cyan-300">Historical model categories</h3>
                      {riskEntries.length === 0 ? (
                        <p className="mt-3 text-sm text-slate-400">No model predictions recorded yet.</p>
                      ) : (
                        <ul className="mt-3 space-y-2 text-sm text-slate-200">
                          {riskEntries.map(([label, score]) => (
                            <li key={label} className="flex items-center justify-between rounded bg-slate-800 px-2 py-2">
                              <span>{label}</span>
                              <span className="font-semibold text-cyan-300">{score}</span>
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
                  <MeasurementHistory key={timeline.patient.patient_id} measurements={timeline.vital_signs} />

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
            </>}
          </section>
        </section>

        <div className="rounded-2xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm text-slate-300 print:hidden">{status}</div>
      </div>
    </main>
  );
}

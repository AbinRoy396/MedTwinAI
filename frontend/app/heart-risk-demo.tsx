"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { apiFetch, apiUrl } from "./workspace-session";

type Prediction = {
  prediction_id: string;
  generated_at: string;
  condition: { id: string };
  model_version?: string | null;
  inputs_used?: Record<string, number> | null;
  image_input?: { width: number; height: number; pixel_sha256: string } | null;
  warning: string;
  model_status?: "candidate_unvalidated" | "synthetic_demo" | "validated";
  prediction: { label: string; confidence_percent: number };
  trust: { disclaimer: string };
  clinical_summary: string;
  top_contributors: { feature: string; value: number }[];
  clinician_review: { status: string };
};

type ReferenceExplanation = {
  artifact_sha256: string;
  model_id?: number;
  model_version?: string;
  metadata?: {disease_model: string; model_version: string; method_detail: string; units: string; research_only: boolean};
  method: string;
  units?: string;
  research_only?: boolean;
  feature_importance?: Record<string, number>;
  quadrant_changes?: Record<string, number>;
};

const reviewLabels: Record<string, string> = {
  pending: "Pending",
  accepted: "Accepted",
  overridden: "Overridden",
  needs_more_information: "Needs more information",
};

type Field = { key: string; label: string; min: number; max: number; step?: "any" };

const diabetesFields: Field[] = [
  { key: "pregnancies", label: "Pregnancies", min: 0, max: 20 },
  { key: "glucose", label: "Glucose (mg/dL)", min: 20, max: 500 },
  { key: "blood_pressure", label: "Diastolic blood pressure (mmHg)", min: 30, max: 200 },
  { key: "skin_thickness", label: "Skinfold thickness (mm)", min: 0, max: 100 },
  { key: "insulin", label: "Insulin (µU/mL)", min: 0, max: 1000 },
  { key: "bmi", label: "Body mass index", min: 10, max: 80, step: "any" },
  { key: "diabetes_pedigree", label: "Diabetes pedigree function", min: 0, max: 3, step: "any" },
  { key: "age", label: "Age (years)", min: 0, max: 120 },
];

const kidneyFields: Field[] = [
  { key: "age", label: "Age (years)", min: 0, max: 120 },
  { key: "bp", label: "Blood pressure (mmHg)", min: 50, max: 200 },
  { key: "sg", label: "Urine specific gravity", min: 1, max: 1.05, step: "any" },
  { key: "al", label: "Urine albumin grade", min: 0, max: 5 },
  { key: "su", label: "Urine sugar grade", min: 0, max: 5 },
  { key: "bgr", label: "Random glucose (mg/dL)", min: 20, max: 500 },
  { key: "bu", label: "Blood urea (mg/dL)", min: 1, max: 300 },
  { key: "sc", label: "Serum creatinine (mg/dL)", min: 0.1, max: 50, step: "any" },
  { key: "sod", label: "Sodium (mEq/L)", min: 100, max: 200 },
  { key: "pot", label: "Potassium (mEq/L)", min: 2, max: 8, step: "any" },
  { key: "hemo", label: "Hemoglobin (g/dL)", min: 3, max: 20, step: "any" },
  { key: "pcv", label: "Packed cell volume (%)", min: 10, max: 60 },
  { key: "wc", label: "White cell count (cells/µL)", min: 1000, max: 50000 },
  { key: "rc", label: "Red cell count (millions/µL)", min: 1, max: 8, step: "any" },
  ...Object.entries({
    rbc: "Red blood cells (0 normal, 1 abnormal)", pc: "Pus cells (0 normal, 1 abnormal)",
    pcc: "Pus cell clumps (0 absent, 1 present)", ba: "Bacteria (0 absent, 1 present)",
    htn: "Hypertension (0 no, 1 yes)", dm: "Diabetes (0 no, 1 yes)",
    cad: "Coronary artery disease (0 no, 1 yes)", appet: "Appetite (0 poor, 1 good)",
    pe: "Pedal edema (0 no, 1 yes)", ane: "Anemia (0 no, 1 yes)",
  }).map(([key, label]) => ({ key, label, min: 0, max: 1 })),
];

const liverFields: Field[] = [
  { key: "age", label: "Age (years)", min: 0, max: 120 },
  { key: "gender", label: "Dataset sex code (0 female, 1 male)", min: 0, max: 1 },
  { key: "total_bilirubin", label: "Total bilirubin (mg/dL)", min: 0.1, max: 50, step: "any" },
  { key: "direct_bilirubin", label: "Direct bilirubin (mg/dL)", min: 0.1, max: 30, step: "any" },
  { key: "alkaline_phosphotase", label: "Alkaline phosphatase (IU/L)", min: 20, max: 2000 },
  { key: "sgpt", label: "ALT (IU/L)", min: 5, max: 2000 },
  { key: "sgot", label: "AST (IU/L)", min: 5, max: 2000 },
  { key: "total_proteins", label: "Total protein (g/dL)", min: 2, max: 10, step: "any" },
  { key: "albumin", label: "Albumin (g/dL)", min: 0.5, max: 6, step: "any" },
  { key: "ag_ratio", label: "Albumin/globulin ratio", min: 0.1, max: 3, step: "any" },
];

const conditionOptions = {
  "heart-disease": { name: "Heart disease", title: "Heart-risk demo", fields: [] },
  diabetes: { name: "Diabetes", title: "Diabetes demo", fields: diabetesFields },
  "chronic-kidney-disease": { name: "Chronic kidney disease", title: "Kidney disease demo", fields: kidneyFields },
  "liver-disease": { name: "Liver disease", title: "Liver disease demo", fields: liverFields },
  pneumonia: { name: "Pneumonia", title: "Pneumonia image demo", fields: [] },
};
type Condition = keyof typeof conditionOptions;

export default function PatientPredictionDemo({ patientId, canReview, onSaved }: { patientId: string; canReview: boolean; onSaved: () => void }) {
  const [condition, setCondition] = useState<Condition>("heart-disease");
  return (
    <div className="space-y-3">
      <label className="flex flex-wrap items-center gap-2 text-sm">
        Prediction condition
        <select className="rounded-lg border border-slate-600 bg-slate-950 px-3 py-2"
          value={condition} onChange={(event) => setCondition(event.target.value as Condition)}>
          {Object.entries(conditionOptions).map(([id, option]) => <option key={id} value={id}>{option.name}</option>)}
        </select>
      </label>
      <PredictionDemo key={condition} patientId={patientId} canReview={canReview} condition={condition} onSaved={onSaved} />
    </div>
  );
}

function PredictionDemo({
  patientId,
  canReview,
  condition,
  onSaved,
}: {
  patientId: string;
  canReview: boolean;
  condition: Condition;
  onSaved: () => void;
}) {
  const { title, name, fields } = conditionOptions[condition];
  const editable = fields.length > 0;
  const imageDemo = condition === "pneumonia";
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [inputs, setInputs] = useState<Record<string, string>>({});
  const [history, setHistory] = useState<Prediction[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [decision, setDecision] = useState("accepted");
  const pendingReviews = useRef(new Map<string, string>());
  const [historyLoading, setHistoryLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [artifactStatus, setArtifactStatus] = useState<string>("unknown");
  const [explainInput, setExplainInput] = useState<{id:string; data:Record<string, number | number[]>}>();
  const [explanation, setExplanation] = useState<{id:string; result:ReferenceExplanation}>();
  const unavailable = artifactStatus === "unavailable";

  useEffect(() => {
    const controller = new AbortController();
    void apiFetch(`${apiUrl}/conditions`, { signal: controller.signal }).then(async response => {
      if (!response.ok) return;
      const entries: {id:string;artifact_status?:string}[] = await response.json();
      if (!controller.signal.aborted) setArtifactStatus(entries.find(item => item.id === condition)?.artifact_status ?? "unknown");
    }).catch(() => {});
    return () => controller.abort();
  }, [condition]);

  useEffect(() => {
    if (!imageFile) {
      setPreview("");
      return;
    }
    const url = URL.createObjectURL(imageFile);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [imageFile]);

  useEffect(() => {
    const controller = new AbortController();

    async function loadHistory() {
      try {
        const response = await apiFetch(`${apiUrl}/patients/${encodeURIComponent(patientId)}`, {
          signal: controller.signal,
        });
        if (!response.ok) throw new Error("History unavailable");
        const { predictions }: { predictions: Prediction[] } = await response.json();
        const matching = predictions.filter((item) => item.condition.id === condition).reverse();
        setHistory(matching);
        setSelectedId(matching[0]?.prediction_id ?? "");
      } catch {
        if (!controller.signal.aborted) setError("Could not load the prediction history.");
      } finally {
        if (!controller.signal.aborted) setHistoryLoading(false);
      }
    }

    void loadHistory();
    return () => controller.abort();
  }, [patientId, condition]);

  async function getSample() {
    const response = await apiFetch(`${apiUrl}/conditions`);
    if (!response.ok) throw new Error("Catalog unavailable");
    const conditions: { id: string; example: Record<string, number> }[] = await response.json();
    const entry = conditions.find((item) => item.id === condition);
    if (!entry) throw new Error("Demo unavailable");
    return entry.example;
  }

  async function loadSample() {
    setBusy(true);
    setError("");
    try {
      const sample = await getSample();
      setInputs(Object.fromEntries(fields.map(({ key }) => [key, String(sample[key] ?? "")])));
    } catch {
      setError("Could not load the benchmark sample.");
    } finally {
      setBusy(false);
    }
  }

  async function runPrediction(values?: Record<string, number>) {
    if (unavailable) return;
    setBusy(true);
    setError("");
    try {
      const payload = imageDemo && imageFile
        ? { pixels: await readBenchmarkPixels(imageFile) }
        : values ?? await getSample();
      const response = await apiFetch(`${apiUrl}/predict/${condition}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...payload, patient_id: patientId }),
      });
      if (response.status === 503) {
        const info = await response.json().catch(() => ({}));
        if (info.detail === "Research model busy. Retry shortly.") {
          setError("The research model is busy. Retry shortly.");
          return;
        }
        setArtifactStatus("unavailable");
        setError("The verified model artifact is unavailable. Restart this view after restoring the artifact.");
        return;
      }
      if (!response.ok) throw new Error("Prediction failed");
      const result: Prediction = await response.json();
      setExplainInput({id:result.prediction_id,data:payload});
      setExplanation(undefined);
      setHistory((items) => [result, ...items]);
      setSelectedId(result.prediction_id);
      onSaved();
    } catch {
      setError(imageDemo ? "Could not run the image prediction. Check that the file is a readable PNG or JPEG."
        : editable ? "Could not run the prediction. Check the input values." : "Could not run the heart-risk demo.");
    } finally {
      setBusy(false);
    }
  }

  function submitInputs(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void runPrediction(Object.fromEntries(fields.map(({ key }) => [key, Number(inputs[key])])));
  }

  async function explainCurrent(item: Prediction) {
    if (explainInput?.id !== item.prediction_id) return;
    setBusy(true);
    setError("");
    setExplanation(undefined);
    try {
      const response = await apiFetch(`${apiUrl}/explain`, {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({model_type: imageDemo ? "pneumonia_benchmark" : "tabular",
          instance_data: explainInput.data, method:"reference"}),
      });
      if (!response.ok) throw new Error("Explanation unavailable");
      const result: ReferenceExplanation = await response.json();
      const identified = imageDemo ? result.model_id === 16 && result.research_only && result.model_version === item.model_version
        : result.metadata?.disease_model === condition && result.metadata.research_only && result.metadata.model_version === item.model_version;
      const effects = imageDemo ? result.quadrant_changes : result.feature_importance;
      if (!identified || !item.model_version || !/^[a-f0-9]{64}$/.test(result.artifact_sha256) ||
          !effects || !Object.values(effects).every(Number.isFinite)) throw new Error("Incompatible explanation");
      setExplanation({id:item.prediction_id,result});
    } catch {
      setError("Research explanation unavailable. Retry the current prediction if needed.");
    } finally {
      setBusy(false);
    }
  }

  async function submitReview(predictionId: string) {
    setBusy(true);
    setError("");
    try {
      const review = JSON.stringify({ predictionId, decision });
      const key = pendingReviews.current.get(review) ?? crypto.randomUUID();
      pendingReviews.current.set(review, key);
      const response = await apiFetch(`${apiUrl}/predictions/${encodeURIComponent(predictionId)}/clinician-review`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Idempotency-Key": key },
        body: JSON.stringify({ decision }),
      });
      if (!response.ok) throw new Error("Review failed");
      const updated: Prediction = await response.json();
      pendingReviews.current.delete(review);
      setHistory((items) => items.map((item) => item.prediction_id === predictionId ? updated : item));
      onSaved();
    } catch {
      setError("Could not save the demo review.");
    } finally {
      setBusy(false);
    }
  }

  const prediction = history.find((item) => item.prediction_id === selectedId);
  const buttonClass = "rounded-lg bg-cyan-400 px-3 py-2 font-semibold text-slate-950 disabled:opacity-50";
  const selectClass = "rounded-lg border border-slate-600 bg-slate-950 px-3 py-2";

  return (
    <section aria-labelledby="prediction-demo-title" className="space-y-4 rounded-2xl border border-slate-700 bg-slate-900 p-6">
      <div>
        <h2 id="prediction-demo-title" className="text-xl font-semibold">{title}</h2>
        <details className="mt-2 text-sm text-amber-200">
          <summary className="cursor-pointer">Research use only · Release model limitations</summary>
          <p>Failed evaluation in v1.6.3 — the synthetic kidney, diabetes and liver classifiers,
            the seven-finding X-ray prototype and two Cleveland heart models had performance or data leakage problems.</p>
          <p>Validation blocked — the release ECG, fusion, medication, tabular pneumonia,
            sepsis and stroke models lack independent evidence. Public benchmarks use separate models.
            Do not use these results for diagnosis.</p>
        </details>
        {canReview && <p className="mt-1 text-sm text-slate-300">
          {imageDemo ? "Use a public benchmark image for this demo. The image is converted to 28 × 28 grayscale pixels in your browser."
            : editable ? "Enter synthetic values or load the benchmark example. Submitting saves the inputs and result to the selected demo patient."
            : "Runs the catalog’s sample inputs and attaches the result to the selected demo patient."}
        </p>}
      </div>
      {canReview && !editable && !imageDemo && <button type="button" className={buttonClass} disabled={busy || historyLoading || unavailable} onClick={() => void runPrediction()}>
        Run sample prediction
      </button>}
      {canReview && imageDemo && (
        <form className="space-y-3" onSubmit={(event) => {
          event.preventDefault();
          if (imageFile && !busy) void runPrediction();
        }}>
          <label className="grid gap-1 text-sm">
            Benchmark chest X-ray (PNG or JPEG)
            <input className={selectClass} type="file" accept="image/png,image/jpeg" disabled={busy} onChange={(event) => {
              const file = event.currentTarget.files?.[0] ?? null;
              setError("");
              if (file && (!["image/png", "image/jpeg"].includes(file.type) || file.size > 10 * 1024 * 1024)) {
                setError("Choose a PNG or JPEG image no larger than 10 MB.");
                setImageFile(null);
                event.currentTarget.value = "";
              } else {
                setImageFile(file);
              }
            }} />
          </label>
          {preview && <img src={preview} alt="Selected benchmark chest X-ray preview" className="max-h-52 max-w-full rounded-lg object-contain" />}
          <button className={buttonClass} disabled={busy || historyLoading || !imageFile || unavailable}>Run pneumonia prediction</button>
        </form>
      )}
      {canReview && editable && (
        <form onSubmit={submitInputs} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            {fields.map(({ key, label, min, max, step }) => (
              <label key={key} className="grid gap-1 text-sm">
                {label}
                <input className={selectClass + " w-full"} type="number" required min={min} max={max} step={step ?? 1}
                  disabled={busy} value={inputs[key] ?? ""}
                  onChange={(event) => setInputs((values) => ({ ...values, [key]: event.target.value }))} />
              </label>
            ))}
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" className={selectClass} disabled={busy} onClick={() => void loadSample()}>Load sample inputs</button>
            <button className={buttonClass} disabled={busy || historyLoading || unavailable}>Run {name.toLowerCase()} prediction</button>
          </div>
        </form>
      )}
      {unavailable && <p role="status" className="text-sm text-amber-200">Model artifact unavailable. Restore the approved artifact and reopen this view.</p>}
      {historyLoading && <p role="status" className="text-sm text-slate-300">Loading prediction history…</p>}
      {error && <p role="alert" className="text-sm text-red-300">{error}</p>}
      {prediction && (
        <div className="space-y-4 rounded-xl bg-slate-950 p-4 text-sm">
          <label className="flex flex-wrap items-center gap-2">
            Prediction history
            <select className={selectClass} value={selectedId} disabled={busy} onChange={(event) => setSelectedId(event.target.value)}>
              {history.map((item) => (
                <option key={item.prediction_id} value={item.prediction_id}>
                  {new Date(item.generated_at).toLocaleString()} · {item.prediction.label}
                </option>
              ))}
            </select>
          </label>
          <p className="font-semibold text-white">{prediction.prediction.label} · {prediction.prediction.confidence_percent}% assigned-category score</p>
          <p>{prediction.model_status === "synthetic_demo" ? "Synthetic demonstration" :
            prediction.model_status === "candidate_unvalidated" ? "Unvalidated public benchmark" :
            prediction.model_status === "validated" ? "Validated release" : "Evidence status unavailable"}</p>
          <p className="text-amber-200">{prediction.warning} {prediction.trust.disclaimer}</p>
          <p>{prediction.clinical_summary}</p>
          {prediction.model_version && <p>Model version {prediction.model_version}</p>}
          {prediction.inputs_used && (
            <details>
              <summary className="cursor-pointer">Saved inputs</summary>
              <dl className="mt-2 grid gap-2 sm:grid-cols-2">
                {Object.entries(prediction.inputs_used).map(([key, value]) => (
                  <div key={key}><dt className="text-slate-400">{fields.find((field) => field.key === key)?.label ?? key.replaceAll("_", " ")}</dt><dd>{value}</dd></div>
                ))}
              </dl>
            </details>
          )}
          {prediction.image_input && (
            <details>
              <summary className="cursor-pointer">Image input record</summary>
              <p className="mt-2">{prediction.image_input.width} × {prediction.image_input.height} grayscale pixels</p>
              <p className="break-all">Pixel SHA-256 {prediction.image_input.pixel_sha256}</p>
            </details>
          )}
          {prediction.top_contributors.length > 0 && (
            <div>
              <h3 className="font-semibold">Top contributing features</h3>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                {prediction.top_contributors.map(({ feature, value }) => (
                  <li key={feature}>{feature.replaceAll("_", " ")} ({value.toPrecision(3)})</li>
                ))}
              </ul>
            </div>
          )}
          {explainInput?.id === prediction.prediction_id && <button type="button" className={buttonClass}
            disabled={busy || unavailable} onClick={()=>void explainCurrent(prediction)}>Explain current prediction</button>}
          {explanation?.id === prediction.prediction_id && <section aria-label="Research reference explanation" className="space-y-2">
            <h3 className="font-semibold">Reference explanation</h3>
            <p>{explanation.result.metadata?.method_detail ?? explanation.result.method} · {explanation.result.metadata?.units ?? explanation.result.units}</p>
            <p className="text-amber-200">Research only. Model sensitivity to the fixed reference does not establish causation or medical localization.</p>
            <ul className="list-disc pl-5">{Object.entries(explanation.result.feature_importance ?? explanation.result.quadrant_changes ?? {})
              .map(([key,value])=><li key={key}>{key.replaceAll("_"," ")}: {value.toPrecision(3)}</li>)}</ul>
            <p className="break-all">Artifact SHA-256 {explanation.result.artifact_sha256}</p>
          </section>}
          <p role="status">Demo review: {reviewLabels[prediction.clinician_review.status]}</p>
          {canReview && <form className="flex flex-wrap items-end gap-3" onSubmit={(event) => {
            event.preventDefault();
            void submitReview(prediction.prediction_id);
          }}>
            <label className="grid gap-1">
              Review decision
              <select className={selectClass} value={decision} disabled={busy} onChange={(event) => setDecision(event.target.value)}>
                <option value="accepted">Accept for demo</option>
                <option value="overridden">Override</option>
                <option value="needs_more_information">Request more information</option>
              </select>
            </label>
            <button className={buttonClass} disabled={busy}>Save demo review</button>
          </form>}
        </div>
      )}
    </section>
  );
}

async function readBenchmarkPixels(file: File): Promise<number[]> {
  const bitmap = await createImageBitmap(file);
  try {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 28;
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Canvas unavailable");
    const side = Math.min(bitmap.width, bitmap.height);
    context.drawImage(bitmap, (bitmap.width - side) / 2, (bitmap.height - side) / 2, side, side, 0, 0, 28, 28);
    const { data } = context.getImageData(0, 0, 28, 28);
    return Array.from({ length: 784 }, (_, index) => {
      const offset = index * 4;
      return Math.round(0.299 * data[offset] + 0.587 * data[offset + 1] + 0.114 * data[offset + 2]);
    });
  } finally {
    bitmap.close();
  }
}

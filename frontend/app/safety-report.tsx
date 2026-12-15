"use client";

import { FormEvent, useEffect, useState } from "react";
import { apiFetch, apiUrl } from "./workspace-session";

type Point = { code:string; measured:string; value:number; unit:string; quality:string; source:string };
type Finding = {
  alert_type:string; explanation:string; patient_factors:string[]; review_action:string;
  missing_information:string[]; medications:string[]; evidence:string;
};
type Report = {
  display_name:string; age:number|null;
  trend_quality:Record<string,string>;
  review_log:{created_at:string; actor:string; decision:string; revision:number; rule_version:string; finding_type:string; current_snapshot:boolean}[];
  chart: {
    as_of:string; medications:{recorded_name:string; strength?:string; formulation?:string; route?:string; started?:string; stopped?:string; schedule?:string}[];
    symptoms:{symptom:string;onset_day?:string}[]; conditions:string[]; allergies:string[]; observations:Point[];
  };
  alerts:{alert_id:string; revision:number; decision:string; finding:Finding;
    history:{actor:string; at:string; decision:string; reason:string}[]}[];
  predictions:{condition:{name:string}; prediction:{label:string}; warning:string; generated_at:string; model_version?:string}[];
  guidance:string[]; guideline_url?:string; limitations:string; rule_version:string;
};
type Reference = {
  indication:string; renal_precautions:string; hepatic_precautions:string; monitoring:string;
  serious_warnings:string[]; interaction_references:string[]; strength:string[]; retrieved:string;
  product:string; version:number; source:string; formulation:string; dose_reference:string;
  selected_adverse_effects_section_6_1:string[]; contraindications:string[]; review_status:string;
};
const field = "min-w-0 rounded-lg border border-slate-600 bg-slate-950 p-2 text-sm text-white";
const button = "rounded-lg bg-cyan-300 px-3 py-2 text-sm font-semibold text-slate-950 disabled:opacity-50";

function Series({points,quality}:{points:Point[];quality:string}) {
  const values = points.map(p=>p.value);
  const high = Math.max(1,...values);
  const safe = quality==="serial";
  const times = points.map(p=>Date.parse(p.measured));
  const coords = values.map((v,i)=>[5+190*(times[i]-times[0])/(times[times.length-1]-times[0]||1),
    45-40*v/high]);
  return <details className="rounded-xl border border-slate-700 bg-slate-950 p-3">
    <summary className="cursor-pointer text-sm">
      <strong className="uppercase text-cyan-200">{points[0].code}</strong>
      <span className="ml-2 text-xs text-slate-400">{quality}</span>
      <div className="mt-1 font-mono">{values.join(" → ")} {points[0].unit}</div>
      {safe && coords.length>1 ? <svg viewBox="0 0 200 50" aria-hidden className="mt-2 h-12 w-full">
        <polyline points={coords.map(x=>x.join(",")).join(" ")} fill="none" stroke="#22d3ee" strokeWidth="2"/>
        {coords.map(([x,y],i)=><circle key={i} cx={x} cy={y} r="3" fill="#a5f3fc"/>)}
      </svg> : <span>Trend unavailable</span>}
    </summary>
    {points.map((p,i)=><p key={i} className="mt-2 text-xs">{p.measured} · {p.value} {p.unit} · {p.source} · {p.quality}</p>)}
  </details>;
}

function ReferenceSearch(){
  const [reference,setReference]=useState<Reference>();
  const [message,setMessage]=useState("");
  const [busy,setBusy]=useState(false);
  async function lookup(e:FormEvent<HTMLFormElement>){
    e.preventDefault();
    const q=String(new FormData(e.currentTarget).get("drug"));
    setReference(undefined); setBusy(true); setMessage("");
    try{
      const matches=await apiFetch(apiUrl+"/medications/search?q="+encodeURIComponent(q));
      if(!matches.ok) throw Error();
      const rows=await matches.json();
      if(rows.length!==1){setMessage("Medication evidence unavailable or insufficient for automated safety assessment.");return;}
      const response=await apiFetch(apiUrl+"/medications/"+rows[0].drug_id+"/references");
      if(!response.ok) throw Error();
      setReference(await response.json());
    }catch{setMessage("Reference unavailable.");}finally{setBusy(false);}
  }
  return <div className="space-y-2">
    <form className="flex flex-wrap gap-2" onSubmit={lookup}>
      <input aria-label="Medication reference" className={field} name="drug" list="supported-products" defaultValue="metformin" required maxLength={100}
        disabled={busy} onChange={()=>{setReference(undefined);setMessage("");}}/>
      <datalist id="supported-products">{["metformin","lisinopril","losartan","amlodipine","atorvastatin",
        "spironolactone","empagliflozin","dapagliflozin","furosemide","glimepiride"].map(name=>
          <option value={name} key={name}/>)}</datalist>
      <button className={button} disabled={busy}>Look up label</button>
    </form>
    <p role="status">{message}</p>
    {reference && <div className="space-y-1 text-sm">
      <a className="text-cyan-300 underline" target="_blank" rel="noreferrer" href={reference.source}>{reference.product} · US DailyMed v{reference.version}</a>
      <p>{reference.formulation} · {reference.strength.join(", ")} · {reference.review_status} · retrieved {reference.retrieved}</p>
      <p>Indications · {reference.indication}</p>
      <p>Warnings · {reference.serious_warnings.join(", ")}</p>
      <p>Selected effects · {reference.selected_adverse_effects_section_6_1.join(", ")}</p>
      <p>Contraindications · {reference.contraindications.join(", ")}</p>
      <p>Renal · {reference.renal_precautions}</p>
      <p>Hepatic · {reference.hepatic_precautions}</p>
      <p>Monitoring · {reference.monitoring}</p>
      <p>Interactions · {reference.interaction_references.join(" ")}</p>
      <a className="block text-cyan-300 underline" href={reference.source} target="_blank" rel="noreferrer">{reference.dose_reference}</a>
    </div>}
  </div>;
}

export default function SafetyReport({patientId,clinician}:{patientId:string;clinician:boolean}){
  const [report,setReport]=useState<Report>();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const [reload,setReload]=useState(0);
  const path=apiUrl+"/patients/"+encodeURIComponent(patientId)+"/safety";
  useEffect(()=>{
    const control=new AbortController();
    setReport(undefined); setError("");
    apiFetch(path,{signal:control.signal}).then(async r=>{
      if(!r.ok)throw Error();
      const data=await r.json();
      if(!control.signal.aborted)setReport(data);
    }).catch(()=>{if(!control.signal.aborted)setError("No accessible synthetic safety report.");});
    return ()=>control.abort();
  },[path,reload]);

  async function save(e:FormEvent<HTMLFormElement>,endpoint:string,extra:object={}){
    e.preventDefault();
    const form=e.currentTarget;
    const inputs=Object.fromEntries([...new FormData(form)].filter(([,v])=>v!==""));
    const body="value" in inputs ? {...inputs,value:Number(inputs.value)} : inputs;
    setBusy(true);setError("");
    try{
      const res=await apiFetch(path+"/"+endpoint,{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({...body,...extra})});
      if(!res.ok){
        if(res.status!==422)setReport(undefined);
        setError(res.status===422?"Check the entry and snapshot dates.":"Could not save. Reload to check access and changes.");
        return;
      }
      setReport(await res.json()); form.reset();
    }catch{setReport(undefined);setError("Connection interrupted. Reload before retrying.");}
    finally{setBusy(false);}
  }
  const notice=error && <div role="alert" className="text-amber-200">{error} <button className="underline" onClick={()=>setReload(x=>x+1)}>Reload report</button></div>;
  if(!report)return notice||<p>Loading safety report…</p>;
  const c=report.chart;
  const gaps=Object.entries(report.trend_quality).filter(([,state])=>!["serial","single"].includes(state));
  const codes=Array.from(new Set(c.observations.map(p=>p.code))).sort((a,b)=>Number(b==="egfr")-Number(a==="egfr"));
  return <section className="space-y-5 rounded-2xl border border-slate-700 bg-slate-900 p-5 text-sm text-slate-200 print:bg-white print:text-black">
    <header className="flex flex-wrap items-center justify-between gap-2">
      <div><p className="text-xs uppercase tracking-widest text-cyan-300">Synthetic · {c.as_of}</p>
        <h2 className="text-xl font-semibold">{clinician?"Medication safety review":"My safety report"}</h2></div>
      <button className={field+" print:hidden"} onClick={()=>window.print()}>Print report</button>
    </header>
    <p className="font-medium">{report.display_name} · {report.age??"Unknown age"} years</p>
    <p>{report.limitations} · {report.rule_version}</p>
    {notice}
    {!clinician && <p className="rounded-xl bg-slate-950 p-3">Only findings released by your clinician appear here. A blank list does not confirm medication safety.</p>}
    <div className="grid gap-4 sm:grid-cols-2">
      <div><h3 className="font-semibold">History and allergies</h3>
        <p>{c.conditions.join(", ")||"History unavailable"}</p>
        <p>Allergies · {c.allergies.join(", ")||"None recorded"}</p>
        {c.symptoms.map((s,i)=><p key={i}>{s.symptom} · onset {s.onset_day||"unknown"}</p>)}
      </div>
      <div><h3 className="font-semibold">Medication history</h3>
        {c.medications.map((m,i)=><p key={i} className="break-words">{m.recorded_name} {m.strength||"strength unknown"} · {m.formulation||"form unknown"} · {m.route||"route unknown"} · {m.schedule||"schedule unknown"} · {m.started||"unknown start"} to {m.stopped||"no stop recorded"}</p>)}
      </div>
    </div>
    <h3 className="font-semibold">Measurements · expand for dates and sources</h3>
    {gaps.length>0 && <aside aria-label="Measurement gaps" className="space-y-2">
      <p>Unavailable trends as of {c.as_of}. These describe the record. Your clinician can explain which tests apply.</p>
      <ul className="flex flex-wrap gap-2">{gaps.map(([code,state])=>
        <li key={code} className="rounded-md border border-amber-300/30 px-2 py-1 text-xs text-amber-100">{code.toUpperCase()} · {state}</li>)}</ul>
    </aside>}
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{codes.map(code=><Series key={code} quality={report.trend_quality[code]} points={c.observations.filter(p=>p.code===code)}/>)}</div>
    <details><summary>Prediction history ({report.predictions.length})</summary>
      {report.predictions.map((p,i)=><p key={i}>{p.condition.name} · {p.prediction.label} · {p.generated_at} · {p.model_version} · {p.warning}</p>)}
    </details>
    {clinician && <><ReferenceSearch/>
      <details className="print:hidden"><summary className="cursor-pointer font-semibold">Record synthetic measurement</summary>
        <form className="mt-3 grid gap-2 sm:grid-cols-2" onSubmit={e=>save(e,"entries")}>
          <label className="grid">Measurement<select name="code" className={field}>
            {Object.keys(report.trend_quality).map(code=><option key={code}>{code}</option>)}
          </select></label>
          <label className="grid">Value<input name="value" className={field} type="number" step="any" min="0" required/></label>
          <label className="grid">Unit<input name="unit" className={field} placeholder="Use chart units, UACR in mg/g" required/></label>
          <label className="grid">Measured<input name="measured" className={field} type="date" max={c.as_of} required/></label>
          <label className="grid">Quality<select name="quality" className={field}>
            <option>unverified</option><option>verified</option><option>conflicting</option>
          </select></label>
          <button className={button} disabled={busy}>Save measurement</button>
        </form>
        <p>Use only synthetic results. Adding evidence requires fresh review.</p>
      </details>
      <details className="print:hidden"><summary className="cursor-pointer font-semibold">Recent review history ({report.review_log.length})</summary>
        {report.review_log.map((row,i)=><p key={i} className="mt-2 break-words">{row.created_at} · {row.actor} · {row.finding_type} · {row.decision} · revision {row.revision} · {row.rule_version} · {row.current_snapshot?"current":"prior snapshot"}</p>)}
      </details>
      <details className="print:hidden"><summary className="cursor-pointer font-semibold">Add synthetic medication or symptom</summary>
        <p>New entries require fresh review of the snapshot. Record synthetic data only.</p>
        <form className="my-3 grid gap-2 sm:grid-cols-2" onSubmit={e=>save(e,"entries")}>
          {["recorded_name","strength","formulation","route","schedule","started","stopped"].map(key=>
            <label key={key} className="grid gap-1">{key.replace("_"," ")}
              <input className={field} name={key} required={key==="recorded_name"} maxLength={120}
                type={["started","stopped"].includes(key)?"date":"text"} max={c.as_of}/></label>)}
          <button className={button} disabled={busy}>Record course</button>
        </form>
        <form className="flex flex-wrap gap-2" onSubmit={e=>save(e,"entries")}>
          <input name="symptom" className={field} placeholder="Symptom" aria-label="Symptom" required/>
          <input name="onset_day" type="date" className={field} aria-label="Onset day" max={c.as_of}/>
          <button className={button} disabled={busy}>Record symptom</button>
        </form>
      </details>
      {report.guidance.map(g=><p key={g}>{g}</p>)}
      {report.guideline_url && <a className="text-cyan-300 underline" href={report.guideline_url} target="_blank" rel="noreferrer">KDIGO 2024 · evidence for clinician assessment</a>}
    </>}
    <h3 className="text-lg font-semibold">{clinician?"Findings":"Clinician-reviewed findings"} ({report.alerts.length})</h3>
    {!report.alerts.length && <p>No findings available for display. This does not establish safety.</p>}
    {report.alerts.map(({finding:f,...a})=><article key={a.alert_id} className="space-y-2 rounded-lg border border-slate-700 p-4">
      <div className="flex flex-wrap justify-between gap-2"><h4 className="font-semibold capitalize text-amber-200">{f.alert_type.replaceAll("_"," ")}</h4><span>{a.decision.replaceAll("_"," ")}</span></div>
      <p>{f.explanation}</p><p className="break-words text-slate-400">{f.medications.join(", ")} · {f.patient_factors.join(" · ")}</p>
      {f.missing_information.length>0 && <p>Missing · {f.missing_information.join(", ")}</p>}
      <p>{clinician?f.review_action:"Discuss this finding with your clinician before any treatment change."}</p>
      {f.evidence.split(" / DailyMed").map((part,i)=>{
        const source=(i?"DailyMed":"")+part;
        const link=source.match(/https:\/\/(dailymed\.nlm\.nih\.gov|kdigo\.org)\/\S+$/);
        return link ? <a key={i} className="block text-xs text-cyan-300 underline" target="_blank" rel="noreferrer"
          href={link[0]}>{source.slice(0,link.index).replace(/ \/ $/,"")}</a> :
          <p key={i} className="break-words text-xs">{source}</p>;
      })}
      {a.history.map((h,i)=><p key={i}>{h.at} · {h.actor} · {h.decision} · {h.reason}</p>)}
      {clinician && <form className="flex flex-wrap gap-2 print:hidden" onSubmit={e=>save(e,"reviews",{alert_id:a.alert_id,revision:a.revision})}>
        <select className={field} aria-label="Review decision" name="decision" defaultValue="" required>
          <option value="" disabled>Choose a decision</option>
          <option value="reviewed">Reviewed · share with patient</option><option value="acknowledged">Acknowledged</option>
          <option value="further_assessment">Further assessment</option><option value="dismissed">Dismiss with reason</option>
        </select>
        <input className={field+" flex-1"} name="reason" aria-label="Review reason" placeholder="Reason for decision" maxLength={500} required/>
        <button className={button} disabled={busy}>Save review</button>
      </form>}
    </article>)}
  </section>;
}

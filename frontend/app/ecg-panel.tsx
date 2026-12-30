"use client";

import {FormEvent, useEffect, useRef, useState} from "react";
import {apiFetch, apiUrl} from "./workspace-session";

type RecordInfo = {
  analysis_id:string; recorded_at:string; analyzed_at:string; sampling_hz:number;
  source_format:string; sample_count:number; input_unit:string; lead:string; version:string;
};
type Summary = RecordInfo & {quality:string; rate_bpm:number|null; classification_status:string};
type Analysis = RecordInfo & {result:{
  preview:[number,number][]; peaks:number[]; quality:string; reason:string|null;
  method:string; limitations:string; classification:{status:string;reason:string};
  measurements:null|{rate_bpm:number; mean_rr_ms:number; median_rr_ms:number; rr_ms:number[];
    sd_rr_ms:number|null; rmssd_ms:number|null}
}};

type ClinicianReview = {review_id:string;analysis_id:string;reviewed_by:string;disposition:string;notes:string;created_at:string};

const field="min-w-0 w-full rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-white";
const button="rounded-lg border border-slate-600 px-3 py-2 hover:bg-slate-800 disabled:opacity-40";
const dateLabel=(iso:string)=>new Date(iso).toLocaleString();
const leads=["I","II","III","aVR","aVL","aVF","V1","V2","V3","V4","V5","V6","MLII"];

function Strip({data}:{data:Analysis}){
  const [windowSize,setSize]=useState(5);
  const [position,setPosition]=useState(0);
  const [markers,setMarkers]=useState(true);
  const fs=data.sampling_hz, duration=data.sample_count/fs;
  const span=Math.min(windowSize,duration), left=Math.min(position,duration-span);
  const {preview,peaks,measurements:m}=data.result;
  const points=preview.filter(([i])=>i/fs>=left && i/fs<=left+span);
  const marked=new Set(peaks);
  const max=Math.max(.1,...preview.map(([,v])=>Math.abs(v)));
  const x=(i:number)=>48+720*(i/fs-left)/span;
  const y=(v:number)=>119-88*v/max;
  return <div className="min-w-0 space-y-3">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <strong>Lead {data.lead} · {fs} Hz · {duration.toFixed(1)} s</strong>
      <span>{dateLabel(data.recorded_at)} · {data.source_format}</span>
    </div>
    <div className="rounded-xl border border-slate-700 bg-slate-950 p-3">
      <div className="flex flex-wrap justify-between gap-2 text-xs">
        <span className="text-teal-300">Waveform preview · mV</span>
        <span>{left.toFixed(1)} – {(left+span).toFixed(1)} seconds · ±{max.toFixed(2)} mV</span>
      </div>
      <svg viewBox="0 0 800 250" role="img" aria-label="ECG waveform envelope in millivolts with candidate peak positions" className="w-full">
        {Array.from({length:21},(_,i)=><path key={i} d={"M"+(48+i*36)+" 16V222"} stroke={i%5?"#14273a":"#294059"}/>)}
        {Array.from({length:9},(_,i)=><path key={i} d={"M48 "+(31+22*i)+"H768"} stroke={i===4?"#456077":"#193048"}/>)}
        <polyline fill="none" stroke="#5eead4" strokeWidth="1.6" vectorEffect="non-scaling-stroke"
          points={points.map(([i,v])=>x(i)+","+y(v)).join(" ")}/>
        {markers && points.filter(([i])=>marked.has(i)).map(([i,v])=>
          <circle key={i} cx={x(i)} cy={y(v)} r="4.5" fill="#fbbf24"><title>{(i/fs).toFixed(3)} s · {v} mV</title></circle>)}
        {[0,.25,.5,.75,1].map(f=><text key={f} x={48+720*f} y="242" fill="#cbd5e1" textAnchor="middle" fontSize="15">{(left+span*f).toFixed(2)} s</text>)}
      </svg>
      <div className="flex flex-wrap items-center gap-3">
        <label>Window <select aria-label="ECG window" className={button+" bg-slate-950"} value={windowSize} onChange={e=>{setSize(+e.target.value);setPosition(0);}}>
          {[2,5,10,120].map(n=><option key={n} value={n}>{n===120?"Full":n+" s"}</option>)}</select></label>
        <label className="text-amber-300"><input type="checkbox" checked={markers} onChange={e=>setMarkers(e.target.checked)}/> Candidate peaks ({peaks.length})</label>
        <input aria-label="ECG start time" className="min-w-0 flex-1 accent-teal-300" type="range" min="0" step=".1" max={duration-span} disabled={duration===span} value={left} onChange={e=>setPosition(+e.target.value)}/>
      </div>
      <p className="mt-2 text-xs text-slate-400">Downsampled min/max display. Markers indicate algorithm locations, not validated wave boundaries.</p>
    </div>
    {!m ? <p role="alert" className="rounded-lg bg-amber-950 p-3 text-amber-100">Insufficient quality · {data.result.reason}. Measurements withheld.</p> :
      <><div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
        {[["Mean rate",m.rate_bpm+" bpm"],["Mean RR",m.mean_rr_ms+" ms"],["Median RR",m.median_rr_ms+" ms"],["Quality","Usable"]].map(([label,value])=>
          <div key={label} className="rounded-xl bg-slate-950 p-3"><div className="text-xs text-slate-400">{label}</div><strong className="text-lg text-teal-200">{value}</strong></div>)}
      </div>
      <p>{m.rmssd_ms===null?"RR variability requires at least 60 seconds and 40 intervals.":"RR standard deviation "+m.sd_rr_ms+" ms · RMSSD "+m.rmssd_ms+" ms. These include all detected intervals, without normal-beat adjudication."}</p>
      <details><summary className="cursor-pointer">Peak times and RR intervals</summary>
        <div className="max-h-44 overflow-y-auto">{peaks.map((p,i)=><p key={p}>{(p/fs).toFixed(3)} s · {i?m.rr_ms[i-1]+" ms since prior peak":"First peak"}</p>)}</div>
      </details></>}
    <aside className="rounded-xl border border-slate-600 p-3">
      <strong>Experimental rhythm classification · {data.result.classification.status}</strong>
      <p>{data.result.classification.reason} The offline rr-svc-v1 experiment had AFIB training examples from only one person. No patient confidence score is available.</p>
    </aside>
    <details><summary className="cursor-pointer">How the measurements were estimated</summary>
      <p>{data.version} · {data.result.method} The mean rate equals 60 divided by the mean interval in seconds. RMSSD describes successive interval differences.</p>
      <p>{data.result.limitations}</p>
    </details>
  </div>;
}

function ClinicianReport({data,patientName}:{data:Analysis;patientName?:string}) {
  const m=data.result.measurements;
  const reportId="ecg-report-"+data.analysis_id;
  return <section id={reportId} aria-label="ECG clinician review report" className="rounded-xl border border-slate-600 bg-slate-950 p-4 space-y-3">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h4 className="font-semibold text-lg">ECG measurement report · clinician review</h4>
      <button type="button" className={button+" print:hidden"} onClick={()=>window.print()}>Print / Save as PDF</button>
    </div>
    <p className="text-sm">Patient: {patientName||"Selected patient"} · Recorded: {dateLabel(data.recorded_at)} · Lead {data.lead} · {data.sampling_hz} Hz</p>
    <p className="text-sm">Analysis ID: {data.analysis_id} · Version: {data.version} · Source: {data.source_format}</p>
    <p>Signal quality: <strong>{data.result.quality}</strong>{data.result.reason?" · "+data.result.reason:""}</p>
    {m?<dl className="grid grid-cols-2 gap-2 text-sm">
      <div><dt>Mean heart rate</dt><dd>{m.rate_bpm} bpm</dd></div>
      <div><dt>Mean RR</dt><dd>{m.mean_rr_ms} ms</dd></div>
      <div><dt>Median RR</dt><dd>{m.median_rr_ms} ms</dd></div>
      <div><dt>RR SD</dt><dd>{m.sd_rr_ms===null?"Not available":m.sd_rr_ms+" ms"}</dd></div>
      <div><dt>RMSSD</dt><dd>{m.rmssd_ms===null?"Not available":m.rmssd_ms+" ms"}</dd></div>
      <div><dt>Candidate R-peaks</dt><dd>{data.result.peaks.length}</dd></div>
    </dl>:<p>Measurements withheld because signal quality is insufficient.</p>}
    <p><strong>AI disease/rhythm classification:</strong> WITHHELD. {data.result.classification.reason}</p>
    <p className="text-xs">Research measurement summary only. No validated diagnosis, ischemia detection, clinical triage, or treatment recommendation. A clinician must interpret the original ECG and clinical context. This report is not a signed medical report.</p>
    <p className="text-xs">Method: {data.result.method}. Limitations: {data.result.limitations}</p>
    <style>{`@media print { body * { visibility: hidden !important; } #${reportId}, #${reportId} * { visibility: visible !important; } #${reportId} { position: absolute; left: 0; top: 0; width: 100%; color: black !important; background: white !important; border: 0 !important; } #${reportId} button { display: none !important; } }`}</style>
  </section>;
}


function ReviewPanel({analysisId,endpoint,usable}:{analysisId:string;endpoint:string;usable:boolean}) {
  const [reviews,setReviews]=useState<ClinicianReview[]>([]);
  const [more,setMore]=useState(false);
  const [offset,setOffset]=useState(0);
  const [notes,setNotes]=useState("");
  const [disposition,setDisposition]=useState(usable?"reviewed":"uninterpretable");
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [loaded,setLoaded]=useState(false);
  useEffect(()=>{
    let active=true;
    setReviews([]);setError("");setLoaded(false);
    apiFetch(endpoint+"/"+analysisId+"/reviews").then(async res=>{
      if(!res.ok)throw Error("Clinician review history unavailable.");
      const rows:ClinicianReview[]=await res.json();
      if(active){setReviews(rows);setOffset(rows.length);setMore(rows.length===50);setLoaded(true);}
    }).catch(()=>{if(active)setError("Clinician review history unavailable. Do not assume this report is approved.");});
    return ()=>{active=false;};
  },[endpoint,analysisId]);
  async function older() {
    setBusy(true);setError("");
    try {
      const res=await apiFetch(endpoint+"/"+analysisId+"/reviews?offset="+offset);
      if(!res.ok)throw Error();
      const rows:ClinicianReview[]=await res.json();
      if(!Array.isArray(rows)||rows.some(row=>row.analysis_id!==analysisId))throw Error();
      setReviews(previous=>[...previous,...rows.filter(row=>!previous.some(r=>r.review_id===row.review_id))]);
      setOffset(offset+rows.length);setMore(rows.length===50);
    } catch {setError("Older annotations unavailable. History is incomplete.");}
    finally {setBusy(false);}
  }
  async function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault();setBusy(true);setError("");
    try {
      const res=await apiFetch(endpoint+"/"+analysisId+"/reviews",{
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({disposition,notes:notes.trim()})
      });
      if(!res.ok)throw Error(res.status===403?"You do not have permission to review this ECG.":"Review could not be saved.");
      const row:ClinicianReview=await res.json();
      setReviews(previous=>[row,...previous]);setOffset(n=>n+1);setNotes("");
    }catch(e){setError(e instanceof Error?e.message:"Review could not be saved.");}
    finally{setBusy(false);}
  }
  return <section className="space-y-3 rounded-xl border border-slate-600 p-4" aria-label="Clinician ECG review">
    <h4 className="font-semibold">Clinician annotations</h4>
    <p className="text-amber-200">Research annotations only. Automated diagnosis remains withheld.</p>
    <p className="text-xs text-slate-300">Signal checks can miss artifacts. Verify the recording independently. Follow-up annotations do not send alerts.</p>
    {!usable&&<p role="alert">Measurements unavailable. Record follow-up or mark this recording uninterpretable.</p>}
    <p className="text-xs text-slate-300">A clinician's disposition records review of experimental measurements. It does not certify an AI diagnosis or create a signed medical report.</p>
    {!loaded&&!error&&<p role="status">Loading review history…</p>}
    {error&&<p role="alert" className="text-amber-200">{error}</p>}
    {loaded&&<form onSubmit={submit} className="space-y-2">
      <label className="block">Disposition
        <select className={field} value={disposition} onChange={e=>setDisposition(e.target.value)}>
          {usable&&<option value="reviewed">Measurements reviewed</option>}
          <option value="needs_follow_up">Needs follow-up</option>
          <option value="uninterpretable">Uninterpretable recording</option>
        </select>
      </label>
      <label className="block">Clinician notes
        <textarea className={field} maxLength={2000} minLength={1} required value={notes}
          onChange={e=>setNotes(e.target.value)} placeholder="Document your assessment and limitations."/>
      </label>
      <button type="submit" disabled={busy||!notes.trim()} className={button}>
        {busy?"Saving…":"Save clinician review"}
      </button>
    </form>}
    <h5 className="font-medium">Review history</h5>
    {loaded&&reviews.length===0&&<p>No clinician review recorded.</p>}
    <ol className="space-y-2">{reviews.map(r=><li key={r.review_id} className="rounded-lg bg-slate-950 p-2">
      <strong>{r.disposition.replaceAll("_"," ")}</strong> · {r.reviewed_by} · {dateLabel(r.created_at)}
      <p className="whitespace-pre-wrap break-words">{r.notes}</p>
    </li>)}</ol>
    {more&&<button type="button" className={button} disabled={busy} onClick={older}>Load older annotations</button>}
  </section>;
}

function History({rows,select,busy}:{rows:Summary[];select:(id:string)=>void;busy:boolean}){
  const trend=rows.filter(r=>r.rate_bpm!==null).reverse();
  return <div className="space-y-2">
    <h4 className="font-semibold">Recording history · newest first</h4>
    {trend.length>1 && <div className="rounded-lg bg-slate-950 p-3">
      <p className="text-xs text-slate-400">Mean rate on this page · oldest to newest · bpm</p>
      <div className="mt-2 flex flex-wrap gap-2 text-teal-200">{trend.map((r,i)=>
        <span key={r.analysis_id} title={dateLabel(r.recorded_at)}>{i>0?"→ ":""}{r.rate_bpm} ({r.source_format})</span>)}</div>
    </div>}
    {rows.map(r=><button key={r.analysis_id} disabled={busy} className={button+" block w-full text-left"}
      onClick={()=>select(r.analysis_id)}>{dateLabel(r.recorded_at)} · {r.lead} · {r.source_format} · {r.quality} · {r.rate_bpm===null?"No rate":r.rate_bpm+" bpm"} · Classification {r.classification_status}</button>)}
  </div>;
}

export default function EcgPanel({patientId,name}:{patientId:string;name?:string}){
  const url=apiUrl+"/digital-twin/"+encodeURIComponent(patientId)+"/experimental-ecg";
  const [open,setOpen]=useState(false);
  const [format,setFormat]=useState("synthetic");
  const [analysis,setAnalysis]=useState<Analysis>();
  const [rows,setRows]=useState<Summary[]>([]);
  const [offset,page]=useState(0);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const pending=useRef<AbortController|null>(null);
  useEffect(()=>()=>pending.current?.abort(),[]);
  async function request(action:"list"|"save"|"view",skip:number,id="",form?:FormData){
    pending.current?.abort();
    const control=new AbortController();
    pending.current=control;
    const signal=control.signal;
    setBusy(true);setError("");setAnalysis(undefined);
    try{
      let selected:Analysis|undefined;
      if(form){
        const body:Record<string,unknown>={format,lead:"II",sampling_hz:250,unit:"mV",recorded_at:new Date().toISOString()};
        if(format!=="synthetic"){
          const file=form.get("waveform") as File;
          if(!file.size||file.size>1500000||!file.name.toLowerCase().endsWith(format==="csv"?".csv":".dat"))
            throw Error("Check the waveform extension and 1.5 MB size limit.");
          body.recorded_at=new Date(String(form.get("recorded"))).toISOString();
          body.sampling_hz=Number(form.get("hz"));body.lead=form.get("lead");body.unit=form.get("unit");
          const bytes=new Uint8Array(await file.arrayBuffer());
          let raw="";
          for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));
          body.waveform_b64=btoa(raw);
          if(format==="wfdb"){
            const header=form.get("header") as File;
            if(!header.name.toLowerCase().endsWith(".hea")||header.size>4096)throw Error("Choose a matching .hea file up to 4096 bytes.");
            body.header=await header.text();
          }
        }
        const res=await apiFetch(url,{signal,method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
        if(!res.ok)throw Error(res.status===422?"Invalid waveform. Check time, lead, rate, units and sample continuity.":"Recording unavailable. Check your access.");
        selected=await res.json();
      }else if(action==="view"){
        const res=await apiFetch(url+"/"+id,{signal});
        if(!res.ok)throw Error("Recording unavailable. Check your access.");
        selected=await res.json();
      }
      const list=await apiFetch(url+"?limit=6&offset="+skip,{signal});
      if(!list.ok)throw Error("Cannot read ECG history. Check access.");
      const data=await list.json();
      if(!signal.aborted){setAnalysis(selected);setRows(data);page(skip);}
    }catch(e){
      if(!signal.aborted){setRows([]);setError(e instanceof Error && !(e instanceof TypeError)?e.message:"Connection interrupted. Check history before retrying.");}
    }finally{if(!signal.aborted)setBusy(false);}
  }
  function submit(e:FormEvent<HTMLFormElement>){
    e.preventDefault();void request("save",0,"",new FormData(e.currentTarget));
  }
  return <details id="review-waveform" className="min-w-0 rounded-2xl border border-teal-800 bg-slate-900 p-5 text-sm text-slate-100" onToggle={e=>{
    const visible=e.currentTarget.open;setOpen(visible);
    if(visible)void request("list",0);
    else{pending.current?.abort();setRows([]);setAnalysis(undefined);}
  }}>
    <summary className="cursor-pointer text-lg font-semibold">ECG · Waveform analysis</summary>
    {open && <div className="mt-4 min-w-0 space-y-4">
      <p>Research only · {name||"Selected patient"} · Use synthetic or authorized de-identified waveforms. No diagnosis, treatment guidance or emergency screening.</p>
      <form onSubmit={submit}><fieldset disabled={busy} className="grid min-w-0 gap-3 sm:grid-cols-2">
        <label>Recording source<select className={field} aria-label="Recording source" value={format} onChange={e=>{setFormat(e.target.value);setAnalysis(undefined);setError("");}}>
          <option value="synthetic">Synthetic · 30 s · II · 250 Hz</option><option value="csv">CSV samples</option><option value="wfdb">WFDB format 16</option>
        </select></label>
        {format!=="synthetic" && <>
          <label>Recorded at · local time<input name="recorded" className={field} type="datetime-local" required/></label>
          <label>Sampling frequency (Hz)<input className={field} name="hz" type="number" min="125" max="500" required/></label>
          <label>Lead<select className={field} name="lead" required><option value="">Choose lead</option>{leads.map(l=><option key={l}>{l}</option>)}</select></label>
          <label>Input unit<select className={field} name="unit" required><option value="">Choose unit</option><option>mV</option><option>uV</option></select></label>
          <label>Waveform<input key={format} className={field} name="waveform" type="file" accept={format==="csv"?".csv":".dat"} required/></label>
          {format==="wfdb"&&<label>WFDB header<input className={field} name="header" type="file" accept=".hea" required/></label>}
          <p className="sm:col-span-2">One channel · 10–120 s · 1.5 MB maximum. CSV requires sample,value starting at sample 0. WFDB requires a .hea and little-endian .dat pair. Photos and PDFs require separately validated digitization. Only a reduced preview is saved.</p>
        </>}
        <button className="self-end rounded-lg bg-teal-300 p-2 font-semibold text-slate-950">Analyze and save ECG</button>
      </fieldset></form>
      {busy && <p role="status">Loading ECG…</p>}
      {error && <p role="alert">{error} <button className="underline" onClick={()=>request("list",0)}>Reload history</button></p>}
      {analysis && <><Strip data={analysis} key={analysis.analysis_id}/><ClinicianReport data={analysis} patientName={name}/><ReviewPanel key={url+analysis.analysis_id} analysisId={analysis.analysis_id} endpoint={url}
        usable={analysis.result.quality==="usable"&&!!analysis.result.measurements}/></>}
      {!busy&&!error&&!rows.length && <p>No ECG recordings on this page.</p>}
      <History rows={rows.slice(0,5)} busy={busy} select={id=>request("view",offset,id)}/>
      <div className="flex gap-2"><button className={button} disabled={busy||offset===0} onClick={()=>request("list",offset-5)}>Newer</button>
        <button className={button} disabled={busy||rows.length<6} onClick={()=>request("list",offset+5)}>Older</button></div>
    </div>}
  </details>;
}

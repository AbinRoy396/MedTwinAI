"use client";

import {useState} from "react";
import probes from "./probe-summary.json";
import inventory from "./research-inventory.json";

const stages = ["Technical","Numerical","Independent"];
const labels = ["All","PASS","FAIL","BLOCKED"];

export default function ResearchEvidence(){
  const [stage,setStage]=useState(2);
  const [filter,setFilter]=useState("All");
  const [blocked,setBlocked]=useState(false);
  function preview(){
    const view=window.open("about:blank","_blank");
    setBlocked(!view);
    if(!view)return;
    view.opener=null;
    const doc=view.document;
    doc.title="MedTwinAI research evidence";
    const heading=doc.createElement("h1");
    heading.textContent="Research only · No clinical authorization";
    const print=doc.createElement("button");
    print.textContent="Print or save PDF";
    print.onclick=()=>view.print();
    const style=doc.createElement("style");
    style.textContent="body{font:14px system-ui;margin:2rem}table{width:100%;text-align:left;border-collapse:collapse}td,th{padding:.5em;border-bottom:1px solid #777}tr{break-inside:avoid}@media print{button{display:none}}";
    const table=doc.createElement("table");
    table.createCaption().textContent=stages[stage]+" / "+filter+" · "+results.length+" of "+inventory.length;
    const header=table.createTHead().insertRow();
    for(const label of ["ID","Model",...stages]){
      const th=doc.createElement("th");
      th.textContent=label;
      header.append(th);
    }
    const body=table.createTBody();
    for(const item of results){
      const row=body.insertRow();
      for(const value of [item.id,item.name,...item.status])row.insertCell().textContent=value;
    }
    doc.body.append(style,heading,print,table);
  }
  const [query,setQuery]=useState("");
  const results=inventory.filter(row=>(filter==="All"||row.status[stage]===filter)
    && (row.id+" "+row.name).toLowerCase().includes(query.trim().toLowerCase()));
  function download(format:"json"|"csv"){
    const rows=results.map(r=>({id:r.id,model:r.name,technical:r.status[0],numerical:r.status[1],independent:r.status[2],use:"Research only"}));
    const text=format==="json"?JSON.stringify(rows,null,2):
      ["id,model,technical,numerical,independent,use",...rows.map(r=>Object.values(r).map(v=>'"'+v.replaceAll('"','""')+'"').join(","))].join("\r\n");
    const link=document.createElement("a");
    link.href=URL.createObjectURL(new Blob([text],{type:format==="json"?"application/json":"text/csv"}));
    link.download="medtwin-research."+format;
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  }
  return <details className="rounded-2xl border border-slate-700 bg-slate-900 p-4 text-slate-100 print:hidden">
    <summary className="cursor-pointer font-semibold text-cyan-200">Research evidence · 28 original models</summary>
    <section aria-label="Evidence explorer" className="mt-4 space-y-4">
      <p className="text-sm text-slate-300">V3.1 research review · Research only. Technical checks cover execution and contracts. Numerical checks use project thresholds. Independent acceptance also requires verified patient separation and outcomes.</p>
      <div className="grid gap-2 sm:grid-cols-3">
        {stages.map((label,i)=><button key={label} aria-pressed={stage===i}
          onClick={()=>{setStage(i);setFilter("All");}}
          className={"flex flex-wrap items-center justify-between gap-2 rounded-xl border px-4 py-3 text-left focus-visible:outline-cyan-200 "+(stage===i?"border-cyan-400 bg-cyan-950":"border-slate-700 bg-slate-950")}>
          <span>{label}</span><strong className="text-xl tabular-nums">{inventory.filter(r=>r.status[i]==="PASS").length} / 28</strong>
        </button>)}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <label className="grid gap-1 text-sm">Find model by ID or name
          <input type="search" className="min-w-0 rounded-lg border border-slate-500 bg-slate-950 px-3 py-2" value={query} onChange={e=>setQuery(e.target.value)}/>
        </label>
        <label className="text-sm">Filter outcome
          <select className="ml-2 rounded-lg border border-slate-600 bg-slate-950 p-2" value={filter} onChange={event=>setFilter(event.target.value)}>
            {labels.map(label=><option key={label}>{label}</option>)}
          </select>
        </label>
        <span className="text-sm text-slate-300" role="status">{results.length} of 28 models</span>
      </div>
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <span>Export filtered models</span>
        <button className="rounded-lg border border-cyan-700 px-3 py-2 disabled:opacity-50" disabled={!results.length} onClick={preview}>PDF preview</button>
        {blocked&&<span role="alert">Allow the preview window to save a PDF.</span>}
        {(["json","csv"] as const).map(format=><button className="rounded-lg border border-cyan-700 px-3 py-2 disabled:opacity-50" disabled={!results.length} key={format} onClick={()=>download(format)}>{format.toUpperCase()}</button>)}
      </div>
      <ul className="max-h-72 overflow-auto rounded-xl bg-slate-950 p-2" tabIndex={0} aria-label="Model results">
        {results.map(row=><li key={row.id} className="flex flex-wrap items-center gap-2 border-b border-slate-800 p-2 text-sm">
          <span className="font-mono text-slate-400">{row.id.padStart(2,"0")}</span>
          <details className="min-w-0 flex-1 break-words">
            <summary className="cursor-pointer py-2 font-semibold text-cyan-100">{row.name}</summary>
            <p>Source: {probes[row.id as keyof typeof probes].source}</p>
            <p>Next evidence: {probes[row.id as keyof typeof probes].next}</p>
            <p className="my-2 text-amber-200">Synthetic check by {probes[row.id as keyof typeof probes].unit}. This checks model response only. It cannot explain patient risk.</p>
          </details>
          <span className="rounded bg-slate-800 px-2 py-1 text-xs">{row.status[stage]}</span>
        </li>)}
      </ul>
      {!results.length && <p>No models match this selection.</p>}
      <p className="text-xs text-amber-200">No model is authorized for clinical use. Automated ECG diagnosis and combined medication predictions remain withheld.</p>
    </section>
  </details>;
}

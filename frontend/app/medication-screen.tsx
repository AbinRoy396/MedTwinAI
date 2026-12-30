"use client";

import {useEffect,useRef,useState} from "react";
import {apiFetch,apiUrl} from "./workspace-session";

type Entry = {name:string;strength?:string;route?:string;form?:string};
type Drug = Entry & {ingredient:string|null;rxcui:string|null;drug_class:string|null;
  origin:string;status:string;product:string};
type Evidence = {product:string;section:string;version:number;url:string};
type Finding = {explanation:string;evidence:Evidence|null};
type Result = {as_of:string|null;notice:string;version:string;rxnorm:string;medications:Drug[];
  warnings:string[];context:(Finding & {ingredient:string;kind:string})[];
  pairs:(Finding & {left:number;right:number;status:string;duplication:string|null;category:string|null})[]};
type Index = {chart:Result|null;unavailable?:string;history:{analysis_id:string;created_at:string;version:string}[];more:boolean};
const btn="min-h-10 rounded-lg border border-slate-600 px-3 py-2 text-left hover:bg-slate-800 disabled:opacity-50";
const field="mt-1 block w-full min-w-0 rounded-lg border border-slate-600 bg-slate-950 p-2";
const pretty=(s:string)=>s.replace(/_/g," ");

function Citation({item}:{item:Finding}){
  const ref=item.evidence;
  return <><p className="my-1">{item.explanation}</p>
    {ref && <a href={ref.url} target="_blank" rel="noopener noreferrer" className="text-teal-300 underline">
      DailyMed · {ref.product} v{ref.version} §{ref.section}</a>}</>;
}

function Drugs({rows}:{rows:Drug[]}){
  return <ul className="grid gap-2 sm:grid-cols-2">{rows.map((m,i)=>
    <li key={i} className="min-w-0 rounded-lg bg-slate-950 p-3">
      <b>{m.name}</b> · {m.origin}
      <p className={m.ingredient?"text-teal-200":"text-amber-200"}>{m.status}
        {m.ingredient && " · "+m.ingredient+" · RxCUI "+m.rxcui}</p>
      <p className="text-xs text-slate-300">{[m.drug_class,m.strength,m.route,m.form,m.product].filter(Boolean).join(" · ")}</p>
    </li>)}</ul>;
}

function Findings({data}:{data:Result}){
  return <div className="space-y-3">
    <p className="text-xs text-slate-300">US reference {data.version} · RxNorm {data.rxnorm} · Chart {data.as_of||"unavailable"}</p>
    <Drugs rows={data.medications}/>
    <h4 className="font-semibold">Pair findings ({data.pairs.length})</h4>
    <p className="text-xs">No severity grades assigned. A study result applies only to its stated endpoint.</p>
    {data.pairs.map((p,i)=><article key={i} className="rounded-lg border border-slate-700 p-3">
      <b>{data.medications[p.left].name} + {data.medications[p.right].name}</b>
      <p className="font-semibold text-amber-200">{pretty(p.status)}{p.duplication && " · "+pretty(p.duplication)}
        {p.category && p.category!=="negative" && " · "+pretty(p.category)}</p>
      <Citation item={p}/>
    </article>)}
    <h4 className="font-semibold">Patient context</h4>
    {data.context.map((f,i)=><div key={i} className="rounded-lg bg-slate-950 p-3">
      <b>{f.ingredient} · {pretty(f.kind)}</b><Citation item={f}/></div>)}
    <ul className="list-disc space-y-1 pl-5 text-amber-100">{data.warnings.map(w=><li key={w}>{w}</li>)}</ul>
    <p>{data.notice}</p>
  </div>;
}

export default function MedicationScreen({patientId,name}:{patientId:string;name?:string}){
  const url=apiUrl+"/digital-twin/"+encodeURIComponent(patientId)+"/experimental-medication-screen";
  const [index,setIndex]=useState<Index>();
  const [draft,edit]=useState<Entry[]>([]);
  const [view,setView]=useState<{title:string;result:Result;digest?:string}>();
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [offset,page]=useState(0);
  const pending=useRef<AbortController|null>(null);
  useEffect(()=>()=>pending.current?.abort(),[]);
  function change(rows:Entry[]){edit(rows);setView(undefined);setError("");}
  async function request(action:"list"|"preview"|"save"|"history",skip=0,id=""){
    pending.current?.abort();
    const control=new AbortController();
    pending.current=control;
    const signal=control.signal;
    setBusy(true);setError("");setView(undefined);
    try{
      let next;
      if(action!=="list"){
        const res=await apiFetch(url+(id?"/"+id:""),id?{signal}:{signal,method:"POST",
          headers:{"Content-Type":"application/json"},body:JSON.stringify({additions:draft,
            expected:action==="save"?view?.digest:undefined})});
        if(!res.ok)throw Error(res.status===409?"Chart changed. Run again.":res.status===422?
          "Check names, identifiers and strength format. Limit 12 total entries.":res.status===503?
          "Reference unavailable. Screening withheld.":"Analysis unavailable. Check access.");
        const data=await res.json();
        next={title:id?"Historical analysis · "+new Date(data.created_at).toLocaleString():
          data.analysis_id?"Saved analysis":"Scenario preview",result:data.result,
          digest:action==="preview"?data.digest:undefined};
      }
      const list=await apiFetch(url+"?offset="+skip,{signal});
      if(!list.ok)throw Error("Cannot read medication history. Check access.");
      const data=await list.json();
      if(!signal.aborted){setIndex(data);setView(next);page(skip);}
    }catch(e){
      if(!signal.aborted){setIndex(undefined);setError(e instanceof Error && !(e instanceof TypeError)?
        e.message:"Connection interrupted. Check history before retrying.");}
    }finally{if(!signal.aborted)setBusy(false);}
  }
  return <details id="review-medicines" className="min-w-0 rounded-2xl border border-teal-800 bg-slate-900 p-5 text-sm text-slate-100 [overflow-wrap:anywhere]"
    onToggle={e=>{if(e.currentTarget.open)void request("list");
      else{pending.current?.abort();setIndex(undefined);change([]);setBusy(false);}}}>
    <summary className="cursor-pointer text-lg font-semibold">Medication safety · Evidence review</summary>
    <div className="mt-4 space-y-4">
      <p>{name||"Selected patient"} · Synthetic safety chart only. Confirm current use separately. Research only. No prescribing or response prediction.</p>
      {busy && <p role="status">Checking access and evidence…</p>}
      {error && <div role="alert">{error} <button className={btn} onClick={()=>request("list")}>Reload chart</button></div>}
      {index && <>
        {index.unavailable && <p role="alert">{index.unavailable}</p>}
        {index.chart && <>
          <h4 className="font-semibold">Recorded courses · {index.chart.as_of||"chart unavailable"}</h4>
          <Drugs rows={index.chart.medications}/>
          {!index.chart.medications.length && <p>No active courses available. Current use unknown.</p>}
          <fieldset disabled={busy} className="min-w-0 space-y-3">
            <legend>Hypothetical additions · 12 entries including chart</legend>
            {draft.map((m,i)=><div key={i} className="grid min-w-0 gap-2 sm:grid-cols-2">
              {(["name","strength","route","form"] as const).map(k=><label key={k}>
                {k==="name"?"Name or RxCUI":k==="strength"?"Strength (optional, e.g. 5 mg)":k+" (optional)"} {i+1}
                <input className={field} autoComplete="off" maxLength={60} value={m[k]||""}
                  onChange={e=>change(draft.map((x,j)=>i===j?{...x,[k]:e.target.value||undefined}:x))}/>
              </label>)}
              <button className={btn} onClick={()=>change(draft.filter((_,j)=>j!==i))}>Remove entry {i+1}</button>
            </div>)}
            <div className="flex flex-wrap gap-2">
              <button className={btn} disabled={draft.length+index.chart.medications.length>=12}
                onClick={()=>change([...draft,{name:""}])}>Add hypothetical medication</button>
              <button className="rounded-lg bg-teal-300 px-4 py-2 font-semibold text-slate-950 disabled:opacity-50"
                disabled={draft.some(x=>!x.name?.trim())||!(draft.length+index.chart.medications.length)}
                onClick={()=>request("preview")}>Run medication screen</button>
            </div>
          </fieldset>
        </>}
        {view && <section className="space-y-3 border-t border-slate-700 pt-3">
          <h4 role="status" className="font-bold text-teal-200">{view.title}</h4>
          <Findings data={view.result}/>
          {view.digest && <button className={btn} disabled={busy} onClick={()=>request("save")}>Save reviewed analysis</button>}
        </section>}
        <h4 className="font-semibold">Saved medication screens</h4>
        {!index.history.length && <p>No saved screens on this page.</p>}
        {index.history.map(h=><button className={btn+" block w-full"} key={h.analysis_id} disabled={busy}
          onClick={()=>request("history",offset,h.analysis_id)}>Open screen · {new Date(h.created_at).toLocaleString()} · {h.version}</button>)}
        <div className="flex gap-2">
          <button className={btn} disabled={busy||offset===0} onClick={()=>request("list",offset-10)}>Newer screens</button>
          <button className={btn} disabled={busy||!index.more} onClick={()=>request("list",offset+10)}>Older screens</button>
        </div>
      </>}
    </div>
  </details>;
}

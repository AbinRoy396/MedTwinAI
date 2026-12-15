"use client";

import {useEffect,useRef,useState} from "react";
import {apiFetch,apiUrl} from "./workspace-session";

type Task="stroke"|"sepsis";
type Metrics={n:number;positive:number;accuracy:number;precision:number|null;sensitivity:number;specificity:number;
  f1:number;roc_auc:number;average_precision:number;brier:number;matrix:number[][]};
type Metadata={version:string;dataset:string;target:string;available:boolean;threshold:number;limitations:string;test:Metrics};
type Output={task:Task;landmark:string;score:number;threshold:number;model_version:string;
  missing:string[];input_summary:Record<string,number|null>;contributions:Record<string,number>;intercept:number};
type Run={run_id:string;result:Output;reviewed_at:string|null;created_at:string};
type Timeline={models:Record<Task,Metadata>;history:Run[];more:boolean;notice:string};
const btn="min-h-10 rounded-lg border border-slate-600 px-3 py-2 hover:bg-slate-800 disabled:opacity-50";
const field="mt-1 w-full min-w-0 rounded-lg border border-slate-600 bg-slate-950 px-2 py-2";
const format=(x:number|null)=>x==null?"—":x.toFixed(3);
const bins=["HR","O2Sat","Temp","SBP","Resp"];
const labels=["Pulse bpm","SpO₂ %","Temp °C","SBP mmHg","Resp / min"];

function Evidence({model:m}:{model:Metadata}){
  const t=m.test;
  return <div className="space-y-3 rounded-xl bg-slate-950 p-4">
    <p className="font-semibold text-teal-200">{m.version} · {m.available?"Research evaluated":"Model unavailable"}</p>
    <p>{m.target}</p>
    <p className="text-amber-100">{m.limitations}</p>
    <h4 className="font-semibold">Held-out evaluation · {m.dataset}</h4>
    <p>{t.n} records · {t.positive} positive · threshold {m.threshold}</p>
    <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
      {Object.entries({"Accuracy":t.accuracy,Precision:t.precision,Sensitivity:t.sensitivity,Specificity:t.specificity,
        F1:t.f1,"ROC-AUC":t.roc_auc,"PR-AUC (AP)":t.average_precision,Brier:t.brier}).map(([k,v])=>
        <div key={k} className="rounded-lg bg-slate-900 p-2"><dt className="text-xs text-slate-300">{k}</dt>
          <dd className="font-mono text-lg">{format(v)}</dd></div>)}
    </dl>
    <table className="w-full text-left text-xs"><caption className="mb-2 text-left">Confusion matrix · counts</caption>
      <thead><tr><th>Observed</th><th>Below cutoff</th><th>At or above</th></tr></thead>
      <tbody>{t.matrix.map(([a,b],i)=><tr key={i}><th>{i?"Positive":"Negative"}</th><td>{a}</td><td>{b}</td></tr>)}</tbody>
    </table>
  </div>;
}

function Details({run,review,busy}:{run:Run;review:()=>void;busy:boolean}){
  const r=run.result;
  return <article className="space-y-2 rounded-lg border border-slate-700 p-3">
    <p className="font-semibold">{r.model_version} · {new Date(run.created_at).toLocaleString()}</p>
    <p>Fictional landmark · {r.landmark}</p>
    <p className="font-mono text-lg">Score {format(r.score)} · cutoff {r.threshold}</p>
    <p>{r.score>=r.threshold?"At or above":"Below"} the research cutoff. Uncalibrated, with no clinical interpretation.</p>
    <p>{Object.entries(r.input_summary).map(([k,v])=>k+" "+(v===null?"missing":Number(v.toFixed(2)))).join(" · ")}</p>
    {r.missing.length>0 && <p className="text-amber-100">Training median used for {r.missing.join(", ")}. Missingness flags included.</p>}
    <details><summary className="cursor-pointer text-teal-200">Explain score</summary>
      <p>Signed log-odds terms add to the intercept ({format(r.intercept)}) before logistic conversion. Associations cannot establish cause.</p>
      {Object.entries(r.contributions).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])).map(([k,v])=>
        <div key={k} className="flex justify-between border-b border-slate-800 py-1">
          <span>{k}</span><span className="font-mono">{v>0?"+":""}{format(v)}</span></div>)}
    </details>
    {run.reviewed_at?<p>Reviewed · {new Date(run.reviewed_at).toLocaleString()}</p>:
      <button disabled={busy} className={btn} onClick={review}>Mark scenario reviewed</button>}
  </article>;
}

export default function ResearchBenchmarks({patientId,name}:{patientId:string;name?:string}){
  const url=apiUrl+"/digital-twin/"+encodeURIComponent(patientId)+"/experimental-v15";
  const [task,choose]=useState<Task>("stroke");
  const [data,setData]=useState<Timeline>();
  const [busy,setBusy]=useState(false);
  const [offset,page]=useState(0);
  const [message,notify]=useState("");
  const pending=useRef<AbortController|null>(null);
  useEffect(()=>()=>pending.current?.abort(),[]);
  async function request(skip:number,body?:object,review?:string){
    pending.current?.abort();
    const control=new AbortController();
    pending.current=control;
    const signal=control.signal;
    setBusy(true);notify("");
    try{
      let note="";
      if(body||review){
        const res=await apiFetch(url+(review?"/"+review+"/review":""),{signal,method:"POST",
          headers:{"Content-Type":"application/json"},body:JSON.stringify(body||{})});
        if(!res.ok)throw Error(res.status===422?"Invalid research scenario. Check input formats.":"Request unavailable. Verify assignment and permission.");
        const out=await res.json();
        note=review?"Scenario reviewed":out.reason||"Saved to research timeline";
      }
      const res=await apiFetch(url+"?offset="+skip,{signal});
      if(!res.ok)throw Error("Research unavailable. Requires an assigned reviewer and an enabled synthetic chart.");
      const next=await res.json();
      if(!signal.aborted){setData(next);page(skip);notify(note);}
    }catch(err){
      if(!signal.aborted){setData(undefined);notify(err instanceof Error && !(err instanceof TypeError)?
        err.message:"Connection interrupted. Check history before retrying.");}
    }finally{if(!signal.aborted)setBusy(false);}
  }
  return <details className="min-w-0 rounded-2xl border border-teal-800 bg-slate-900 p-5 text-sm text-slate-100 [overflow-wrap:anywhere]"
    onToggle={e=>{if(e.target!==e.currentTarget)return;
      if(e.currentTarget.open)void request(0);
      else{pending.current?.abort();setData(undefined);setBusy(false);notify("");}}}>
    <summary className="cursor-pointer text-lg font-semibold">Research lab · Stroke and sepsis</summary>
    <div className="mt-4 space-y-4">
      <p>{name||"Synthetic patient"} · Fictional inputs only. No clinical use, diagnosis or triage.</p>
      {busy && <p role="status">Checking permission…</p>}
      {message && <p role="status" className="text-amber-100">{message}</p>}
      {data && <>
        <div className="flex flex-wrap gap-2">
          {(["stroke","sepsis"] as const).map(k=><button className={btn+(task===k?" bg-teal-900":"")}
            key={k} aria-pressed={task===k} disabled={busy} onClick={()=>{choose(k);notify("");}}>
            {k==="stroke"?"Stroke history":"ICU label transition"}</button>)}
        </div>
        <Evidence model={data.models[task]}/>
        <form key={task} onSubmit={e=>{
          e.preventDefault();
          const fd=new FormData(e.currentTarget);
          const value=(k:string)=>fd.get(k)===""?null:Number(fd.get(k));
          const common={task,synthetic:true,age:value("age"),landmark:new Date(String(fd.get("time"))).toISOString()};
          void request(0,task==="stroke"?{...common,bmi:value("bmi"),survey_sex:value("sex"),hypertension:value("bp")}:
            {...common,hours:Array.from({length:6},(_,i)=>({hour:i+1,...Object.fromEntries(bins.map(k=>[k,value(k+i)]))}))});
        }}>
          <fieldset className="min-w-0 space-y-3" disabled={busy||!data.models[task].available}>
            <legend className="font-semibold">Synthetic example · editable</legend>
            <label className="block">Prediction timestamp · local time<input type="datetime-local" required name="time" defaultValue="2025-06-15T12:00" className={field}/></label>
            <label className="block">Age {task==="stroke"?"20–80 (80 represents 80+)":"18–110"}
              <input type="number" name="age" required step={task==="stroke"?1:"any"} defaultValue={58} className={field}/></label>
            {task==="stroke"?<div className="grid min-w-0 gap-2 sm:grid-cols-3">
              <label>Survey sex<select className={field} name="sex" defaultValue="2"><option value="1">Male</option><option value="2">Female</option></select></label>
              <label>BMI<input className={field} name="bmi" defaultValue={27} type="number" step="any"/></label>
              <label>Hypertension history<select className={field} name="bp" defaultValue="1"><option value="">Unknown</option><option value="1">Yes</option><option value="0">No</option></select></label>
            </div>:<>
              <p>First six consecutive ICU hours, ending at prediction time. Enter at least two pulse and two respiratory readings. No laboratory inputs. Empty bins are omitted from means.</p>
              {Array.from({length:6},(_,i)=><fieldset key={i} className="grid min-w-0 grid-cols-2 gap-2 sm:grid-cols-5">
                <legend>Hour {i+1}</legend>{bins.map((k,j)=><label className="min-w-0 text-xs" key={k}>{labels[j]}
                  <input type="number" step="any" className={field} name={k+i} defaultValue={[88+i,96,"",120,18][j]}/></label>)}</fieldset>)}
            </>}
            <button className="rounded-lg bg-teal-300 px-4 py-2 font-semibold text-slate-950">Score and save scenario</button>
          </fieldset>
        </form>
        <h4 className="font-semibold">Research timeline · newest first</h4>
        <p>{data.notice} Compare only like tasks and versions. Review marks acknowledgment only.</p>
        {data.history.map(run=><Details key={run.run_id} run={run} busy={busy} review={()=>request(offset,undefined,run.run_id)}/>)}
        <div className="flex gap-2"><button className={btn} disabled={busy||!offset} onClick={()=>request(offset-10)}>Newer runs</button>
          <button className={btn} disabled={busy||!data.more} onClick={()=>request(offset+10)}>Older runs</button></div>
      </>}
    </div>
  </details>;
}

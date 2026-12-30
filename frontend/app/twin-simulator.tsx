"use client";

import {useEffect, useState, useRef} from "react";
import Anatomy from "./anatomy";
import {apiFetch, apiUrl} from "./workspace-session";

const indicators = [
  ["egfr","Kidney · eGFR","mL/min/1.73 m²"], ["glucose","Diabetes · Glucose","mg/dL"],
  ["hba1c","Diabetes · HbA1c","%"], ["blood_pressure_systolic","Heart · Systolic BP","mmHg"],
  ["ldl_cholesterol","Heart · LDL","mg/dL"], ["alt","Liver · ALT","U/L"], ["ast","Liver · AST","U/L"],
  ["bilirubin","Liver · Bilirubin","mg/dL"], ["oxygen_saturation","Respiratory · Oxygen saturation","%"],
  ["respiratory_rate","Respiratory · Breathing rate","breaths/min"]
];
type Config = {indicator:string; horizon_days:number; step_days:number; slope_multiplier:number};
type Point = {date:string; estimate:number; illustrative_lower:number; illustrative_upper:number};
type Projection = {points:Point[]; slope_per_day:number|null};
type Summary = {simulation_id:string; created_at:string; status:string; method_version:string; configuration:Config};
type Run = Summary & {output:{
  explanation?:{measurement_bounds:[number,number];relative_percent?:(number|null)[]|null}|null;
  sources?:{version:string;measurement_days:number;medication_records:number;research_events:number;waveform_link:"unverified";image_link:"unverified"}|null;
  timeline?:{date:string;category:string}[]|null;
  evidence?: {
    personal_baseline?:{
      prior_count:number; prior_mean:number; prior_sd:number; prior_median?:number|null;
      prior_min?:number|null; prior_max?:number|null; prior_mad?:number|null;
      prior_slope_per_day?:number|null; latest_change:number; previous_change?:number|null;
      latest_rate_per_day?:number|null; recent_three_mean:number; recent_three_sd?:number|null;
      previous_change_percent?:number|null; baseline_change_percent?:number|null; outside_prior_range?:boolean|null;
      intervals_per_30_days?:number|null;
    }|null;
    quality?:{conflicting_utc_dates:number; unknown_source_count:number; missing_units:number}|null;
    days_since_reading?:number|null; horizon_elapsed?:boolean|null;
    cutoff:string; unavailable_at_cutoff:number; observed_span_days:number;
    longest_gap_days:number; horizon_exceeds_history:boolean; calibrated:false;
  } | null;
  history:{measured_at:string; value:number}[]; unit:string; excluded:number; reason:string|null;
  baseline:Projection; alternative:Projection; difference:number|null; direction:string|null; disclaimer:string
}};
const control="rounded-lg border border-slate-600 bg-slate-950 p-2 text-sm text-white disabled:opacity-50";
const day=(s:string)=>s.slice(0,10);

function Comparison({run}:{run:Run}){
  const {output:o,configuration:c}=run;
  const [index,setIndex]=useState(o.baseline.points.length-1);
  const [filter,setFilter]=useState("all");
  const events=o.timeline?.filter(e=>filter==="all"||e.category.startsWith(filter));
  const a=o.baseline.points,b=o.alternative.points;
  const history=o.history;
  const reference=o.evidence?.personal_baseline;
  const quality=o.evidence?.quality;
  const relative=o.explanation?.relative_percent?.at(-1);
  const format=(v?:number|null)=>v==null?"Unavailable":String(+v.toFixed(4));
  const start=history[0]?.measured_at ?? "", last=history.at(-1)?.measured_at ?? "";
  const end=a.at(-1)?.date||last;
  const values=[...history.map(h=>h.value),...[...a,...b].flatMap(p=>[p.illustrative_lower,p.illustrative_upper])];
  const low=Math.min(...values),high=Math.max(...values);
  const x=(d:string)=>58+632*(Date.parse(day(d))-Date.parse(day(start)))/(Date.parse(day(end))-Date.parse(day(start))||1);
  const y=(v:number)=>190-155*(v-low)/(high-low||1);
  const line=(ps:Point[],field:"estimate"|"illustrative_upper"|"illustrative_lower")=>
    ps.map(p=>x(p.date)+","+y(p[field])).join(" ");
  return <div className="space-y-4" aria-live="polite">
    <p className="text-xs text-slate-300">Saved {new Date(run.created_at).toLocaleString()} · {c.horizon_days} days · {c.step_days}-day step · {c.slope_multiplier}× sensitivity</p>
    <p>{history.length} usable observations · {o.excluded} excluded · {o.unit} {last && "· Last reading "+day(last)}</p>
    {history.length>0 && <details className="rounded-xl border border-slate-700 p-3">
      <summary className="cursor-pointer text-cyan-200">Measurement gaps</summary>
      <p className="my-2 text-xs text-slate-300">Elapsed whole days between usable readings. No values are filled in. A gap does not establish that a scheduled visit was missed.</p>
      {history.length===1 ? <p>A second reading is needed to calculate gaps.</p> :
        <ol className="max-h-44 space-y-2 overflow-y-auto" tabIndex={0}>{history.slice(1).map((h,i)=>{
          const gap=Math.floor((Date.parse(h.measured_at)-Date.parse(history[i].measured_at))/86400000);
          return <li key={i} className="grid grid-cols-[auto_1fr_auto] items-center gap-2 text-xs tabular-nums">
            <time>{day(h.measured_at)}</time>
            <div className="rounded bg-slate-800"><div className="h-2 rounded bg-cyan-400" style={{width:Math.min(100,gap*100/Math.max(1,o.evidence?.longest_gap_days??gap))+"%"}}/></div>
            <span>{gap} days</span>
          </li>;
        })}</ol>}
    </details>}
    {o.sources ? <section aria-label="Snapshot sources" className="rounded-xl border border-cyan-900 bg-gradient-to-br from-cyan-950 to-slate-950 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="font-semibold text-white">Evidence at cutoff</h4>
        <span className="rounded-full bg-slate-950 px-3 py-1 font-mono text-xs text-cyan-200">{o.sources.version}</span>
      </div>
      <dl className="my-3 grid gap-2 sm:grid-cols-3">
        {[[o.sources.measurement_days,"Days measured"],[o.sources.medication_records,"Medication entries"],[o.sources.research_events,"Prediction entries"]].map(([value,label])=>
          <div key={label} className="flex items-center gap-3 rounded-lg bg-slate-950/70 p-3">
            <dt className="text-xs text-slate-200">{label}</dt>
            <dd className="order-first text-2xl font-semibold tabular-nums text-cyan-100">{value}</dd>
          </div>)}
      </dl>
      <p className="text-xs text-slate-300">Counts cover this indicator and the saved timeline. ECG and image links are unverified. Only measured values drive these scenarios.</p>
    </section> : <p className="text-xs text-slate-300">Source counts unavailable for this earlier snapshot.</p>}
    <section aria-label="Snapshot timeline" className="rounded-xl border border-slate-700 bg-slate-950 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h4 className="font-semibold text-white">Chart timeline</h4>
        <select aria-label="Filter chart entries" className={control} value={filter} onChange={e=>setFilter(e.target.value)}>
          <option value="all">All entries</option><option value="medication_">Medication</option>
          <option value="lab_result">Laboratory</option><option value="prediction">Research predictions</option>
        </select>
      </div>
      <p className="my-2 text-xs text-slate-300">Up to 30 recent entries at the cutoff. Chart entries may repeat. Medication records do not verify doses taken.</p>
      {events?.length ? <ol className="max-h-48 overflow-y-auto" tabIndex={0}>{events.map((e,i)=>
        <li key={i} className="flex flex-wrap gap-x-4 border-l-2 border-cyan-700 py-1 pl-3">
          <time className="font-mono text-xs text-cyan-200">{e.date}</time>
          <span className="capitalize">{e.category==="prediction"?"Research prediction":e.category.replaceAll("_"," ")}</span>
        </li>)}</ol> : <p>{events?"No matching entries in this snapshot.":"Timeline unavailable in this snapshot."}</p>}
    </section>
    <details className="rounded-xl border border-slate-700 p-3 text-sm text-slate-300">
      <summary className="cursor-pointer font-medium text-cyan-200">Model evidence and limits</summary>
      <p className="my-2">This simulation extends a measured trend. Changing its slope explores an assumption. The shaded ranges have no verified coverage.</p>
      <dl className="grid gap-2 sm:grid-cols-3">
        {[["Technical checks","25 / 28"],["Numerical criteria","6 / 28"],["Independent passes","0 / 28"]].map(([label,value])=>
          <div key={label} className="rounded-lg bg-slate-950 p-3"><dt>{label}</dt><dd className="text-xl text-white">{value}</dd></div>)}
      </dl>
      <p className="mt-2">V3 original model inventory, separate from this trend. Research only. Automated ECG diagnosis remains withheld.</p>
    </details>
    {o.evidence ? <section aria-label="Simulation evidence" className="rounded-xl border border-slate-700 bg-slate-950 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="font-semibold text-white">Observation window</h4>
        <span className="rounded-full bg-violet-950 px-3 py-1 text-xs text-violet-100">
          {o.reason ? "Simulation withheld" : "Research simulation · Uncalibrated"}
        </span>
      </div>
      <dl className="my-3 grid grid-cols-2 gap-3 text-xs text-slate-300 sm:grid-cols-3">
        <div><dt>History span</dt><dd className="text-lg text-white">{history.length > 1 ? o.evidence.observed_span_days+" days" : "Unknown"}</dd></div>
        <div><dt>Longest gap</dt><dd className="text-lg text-white">{history.length > 1 ? o.evidence.longest_gap_days+" days" : "Unknown"}</dd></div>
        <div><dt>Excluded by time</dt><dd className="text-lg text-white">{o.evidence.unavailable_at_cutoff}</dd></div>
        <div><dt>Days since reading at cutoff</dt><dd className="text-lg text-white">{o.evidence.days_since_reading ?? "Unknown"}</dd></div>
        <div><dt>Usable readings</dt><dd className="text-lg text-cyan-200">{history.length}</dd></div>
        <div><dt>Other exclusions</dt><dd className="text-lg text-white">{o.excluded-o.evidence.unavailable_at_cutoff}</dd></div>
      </dl>
      {o.evidence.horizon_elapsed && <p className="mb-3 rounded-lg bg-amber-950 p-3 text-sm text-amber-100">Historical scenario only. The simulation ended on or before the cutoff date.</p>}
      {!history.length && <p>No eligible readings were available at this cutoff.</p>}
      {quality && <p className="my-2 text-sm text-amber-100">Days with conflicting values {quality.conflicting_utc_dates} · Unknown sources {quality.unknown_source_count} · Missing units {quality.missing_units}</p>}
      {reference ? <details className="my-3">
        <summary className="cursor-pointer text-cyan-200">Personal baseline</summary>
        <p className="my-2 text-sm">The prior {reference.prior_count} readings exclude the latest observation. Values are in {o.unit}. Variation describes recorded measurements and does not quantify measurement error.</p>
        <dl className="grid grid-cols-1 gap-2 text-sm sm:grid-cols-2">
          {Object.entries({
            "Prior mean":reference.prior_mean,"Prior median":reference.prior_median,
            "Prior standard deviation":reference.prior_sd,"Prior median absolute deviation":reference.prior_mad,
            "Prior minimum":reference.prior_min,"Prior maximum":reference.prior_max,
            "Prior linear slope per day":reference.prior_slope_per_day,
            "Latest minus prior mean":reference.latest_change,"Latest minus previous":reference.previous_change,
            "Change from prior mean (%)":reference.baseline_change_percent,
            "Change from previous (%)":reference.previous_change_percent,
            "Latest change per day":reference.latest_rate_per_day,
            "Last three mean":reference.recent_three_mean,"Last three standard deviation":reference.recent_three_sd,
            "Average intervals per 30 days":reference.intervals_per_30_days
          }).map(([label,value])=><div key={label}><dt>{label}</dt><dd className="text-cyan-200">{format(value)}</dd></div>)}
        </dl>
        {reference.outside_prior_range && <p>The latest reading is outside this patient's earlier range. This comparison uses only the recorded history.</p>}
      </details> : <p className="my-2 text-sm">No personal baseline in this snapshot. Calculation requires four usable readings at least 24 hours apart.</p>}
      <p className="text-xs text-slate-300">Only readings measured and recorded by <time dateTime={o.evidence.cutoff}>{new Date(o.evidence.cutoff).toUTCString()}</time> were eligible. Durations show whole days.</p>
      {!o.reason && o.evidence.horizon_exceeds_history && <p className="mt-2 text-sm text-amber-200">The simulated horizon is longer than the observed history. The trend may not persist over this distance.</p>}
    </section> : <p className="text-sm text-amber-200">This earlier snapshot has no verified observation cutoff.</p>}
    {o.reason && <p className="rounded-lg bg-amber-950 p-3 text-amber-100">Insufficient data · {o.reason}. Check dates and units in the twin timeline.</p>}
    {history.length>0 && <div className="rounded-xl bg-slate-950 p-3">
      <div className="flex flex-wrap gap-4 text-xs"><span>● Recorded</span><span className="text-cyan-300">A · Baseline</span>
        <span className="text-violet-300">B · Hypothetical</span><span>Shading · illustrative bounds</span></div>
      <div tabIndex={0} role="region" aria-label="Scrollable trend chart" style={{contain:"inline-size"}} className="overflow-x-auto focus-visible:outline-cyan-300">
      <svg viewBox="0 0 750 230" role="img" aria-label={"Recorded and projected measurements in "+o.unit+". Exact readings follow."} className="w-full min-w-[640px]">
        {[low,(low+high)/2,high].map((v,i)=><g key={i}><path d={"M58 "+y(v)+"H690"} stroke="#334155"/>
          <text x="52" y={y(v)+4} textAnchor="end" fill="#cbd5e1" fontSize="12">{+v.toFixed(2)}</text></g>)}
        <path d={"M"+x(last)+" 25V195"} stroke="#94a3b8" strokeDasharray="4 5"/>
        <polyline points={history.map(h=>x(h.measured_at)+","+y(h.value)).join(" ")} stroke="white" fill="none" strokeWidth="2"/>
        {history.map((h,i)=><circle key={i} cx={x(h.measured_at)} cy={y(h.value)} r="3" fill="white"><title>{day(h.measured_at)} · {h.value}</title></circle>)}
        {[a,b].map((ps,i)=>ps.length>0 && <g key={i} color={i?"#c4b5fd":"#22d3ee"}>
          <polygon points={line(ps,"illustrative_upper")+" "+line([...ps].reverse(),"illustrative_lower")} fill="currentColor" opacity=".14"/>
          <polyline points={line(ps,"estimate")} stroke="currentColor" strokeWidth="2.5" strokeDasharray={i?"6 4":undefined} fill="none"/>
          {ps.map((p,j)=><circle key={j} onClick={()=>setIndex(j)} cx={x(p.date)} cy={y(p.estimate)} r={j===index?5:3} fill="currentColor"><title>{p.date} · {p.estimate}</title></circle>)}
        </g>)}
        <text x="58" y="218" fill="white" fontSize="13">{day(start)}</text>
        <text x="690" y="218" fill="white" textAnchor="end" fontSize="13">{day(end)}</text>
      </svg>
      </div>
      <p className="mb-3 text-xs text-slate-300 md:hidden">Scroll the chart horizontally or expand the table for exact readings.</p>
      {a.length>0 && <><label className="flex items-center gap-3">Projection date
        <select className={control} value={index} onChange={e=>setIndex(+e.target.value)}>{a.map((p,i)=><option key={p.date} value={i}>{p.date}</option>)}</select></label>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">{[a[index],b[index]].map((p,i)=><div key={i} className="rounded-lg border border-slate-700 p-3">
          <p className={i?"text-violet-300":"text-cyan-300"}>{i?"B · Hypothetical":"A · Baseline"}</p>
          <strong className="text-xl">{p.estimate} {o.unit}</strong><p>Illustrative range {p.illustrative_lower} – {p.illustrative_upper}</p>
          <p>Trend {(i?o.alternative:o.baseline).slope_per_day} {o.unit} per day</p></div>)}</div>
        <p className="mt-3">At day {c.horizon_days}, B is {o.direction} · B − A = {o.difference} {o.unit}</p>
        {o.explanation && <p>Projection bounds {o.explanation.measurement_bounds.join(" – ")} {o.unit}.
          {relative!=null ? " Change relative to A "+relative+"%." : relative===null ? " Relative change is undefined at zero." : ""}</p>}</>}
    </div>}
    <details><summary className="cursor-pointer">Recorded observations and projection table</summary>
      {history.map((h,i)=><p key={i}>{h.measured_at} · {h.value} {o.unit}</p>)}
      {a.map((p,i)=><p key={p.date}>{p.date} · A {p.estimate} ({p.illustrative_lower}–{p.illustrative_upper}) · B {b[i].estimate} ({b[i].illustrative_lower}–{b[i].illustrative_upper}) {o.unit}</p>)}
    </details>
    <p>{run.method_version} · A uses the median rate between pairs of readings. B scales that rate and refits the center line. Gaps and outliers can distort both. Shaded ranges are illustrative and uncalibrated.</p>
    <p className="text-amber-100">{o.disclaimer}</p>
  </div>;
}

type JournalView={revision:number;method_version:string;output:Run["output"];
  provenance?: {schema_version:string;journal_sha256:string;configuration_sha256:string;revision_count:number;scope:string};
  comparisons?: {multiplier:number;projection:Run["output"]["alternative"];difference:number|null;reason:string|null}[]};
type JournalEvidence={revision:number;as_of:string;withdrawn:number;superseded:number;
  modalities:Record<string,{count:number;withheld:number;latest:string|null}>;fusion_available:false};
type Encounter={encounter_id:string;created_at:string;revision:number};
type Revision={revision:number;accepted_at:string;source:string;reference:string;measured:string;recorded:string;indicator:string;value:number|null;unit:string};
const journalId=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function ResearchJournal({patientId}:{patientId:string}){
  const url=apiUrl+"/digital-twin/"+encodeURIComponent(patientId)+"/experimental-encounters";
  const [id,setId]=useState("");
  const [indicator,setIndicator]=useState("egfr");
  const [expected,setExpected]=useState<number>();
  const [view,setView]=useState<JournalView>();
  const [error,setError]=useState("");
  const [pending,setPending]=useState(false);
  const [withdraw,setWithdraw]=useState(false);
  const [streams,setStreams]=useState<Encounter[]>();
  const [changes,setChanges]=useState<Revision[]>();
  const [evidence,setEvidence]=useState<JournalEvidence>();
  const [offset,setOffset]=useState(0);
  const request=useRef<AbortController|null>(null);
  const retry=useRef<{key:string;body:string}|null>(null);
  const unit=indicators.find(([key])=>key===indicator)![2];
  useEffect(()=>()=>request.current?.abort(),[]);
  function reset(next:string){
    setId(next);setExpected(undefined);setView(undefined);setError("");setWithdraw(false);
    setChanges(undefined);setStreams(undefined);setEvidence(undefined);
    retry.current=null;
  }
  async function browse(target:"streams"|"changes"|"evidence",cursor=0){
    if(request.current)return;
    const controller=new AbortController();
    request.current=controller;
    setPending(true);setError("");setStreams(undefined);setChanges(undefined);setEvidence(undefined);
    if(target!=="evidence")setView(undefined);
    try{
      const cutoff=view?.output.evidence?.cutoff;
      const query=cutoff?"?"+new URLSearchParams({cutoff,...(view.revision>0?{through_revision:String(view.revision)}:{})}):"";
      const path=target==="evidence"?"/"+id+"/evidence"+query:target==="streams"?"?limit=6&offset="+cursor:
        "/"+id+"/revisions?limit=6"+(cursor?"&before="+cursor:"");
      const response=await apiFetch(url+path,{signal:controller.signal,cache:"no-store"});
      if(!response.ok)throw Error();
      const items=await response.json();
      if(controller.signal.aborted)return;
      if(target==="evidence"){
        if(!items||typeof items.modalities!=="object")throw Error();
        setEvidence(items);
      }else{
        if(!Array.isArray(items))throw Error();
        if(target==="streams"){setOffset(cursor);setStreams(items);}
        else setChanges(items);
      }
    }catch{
      if(!controller.signal.aborted){setExpected(undefined);setError("Journal history unavailable. Check access and try again.");}
    }finally{
      request.current=null;
      if(!controller.signal.aborted)setPending(false);
    }
  }
  async function send(action:"create"|"replay"|"write",data?:FormData,asOf?:Revision,compare=false){
    if(request.current)return;
    const controller=new AbortController();
    request.current=controller;
    setPending(true);setError("");setView(undefined);setChanges(undefined);setStreams(undefined);setEvidence(undefined);
    try{
      let endpoint=url, body:string;
      const now=new Date().toISOString();
      const entered=data?.get("cutoff");
      const cutoff=asOf?.accepted_at||(entered?entered+"Z":undefined);
      if(action==="replay"){
        if(cutoff)setExpected(undefined);
        if(asOf)setIndicator(asOf.indicator);
        endpoint+="/"+id+"/snapshot";
        body=JSON.stringify({cutoff:cutoff||now,settings:{indicator:asOf?.indicator??indicator},...(asOf?{through_revision:asOf.revision}:{}),...(compare?{multipliers:[.75,1.25]}:{})});
      }else{
        const change=action==="write"?{
          expected,indicator,unit,source:data?.get("source"),reference:data?.get("reference"),
          measured:data?.get("measured")+"Z",value:withdraw?null:Number(data?.get("value"))
        }:null;
        if(change)endpoint+="/"+id+"/revisions";
        // Repeat the exact request after a lost response, including recording time.
        const key=JSON.stringify([endpoint,change]);
        if(retry.current?.key!==key){
          retry.current={key,body:JSON.stringify({request_id:crypto.randomUUID(),...(change&&{...change,recorded:now})})};
        }
        body=retry.current.body;
      }
      const response=await apiFetch(endpoint,{method:"POST",body,signal:controller.signal,headers:{"Content-Type":"application/json"}});
      if(controller.signal.aborted)return;
      if(!response.ok){
        if([403,404,409,401].includes(response.status))setExpected(undefined);
        setError(response.status===409?"Revision conflict. Review the latest readings and check the reference before trying again.":
          response.status===422?"Check the dates, value, unit and reference. Dates cannot be in the future.":
          "Journal unavailable. Check the encounter ID and access permissions.");
        return;
      }
      const result=await response.json();
      if(controller.signal.aborted)return;
      if(action==="create"){
        if(!journalId.test(result.encounter_id))throw Error();
        reset(result.encounter_id);setExpected(0);
      }else if(action==="replay"){
        setView(result);
        setExpected(cutoff?undefined:result.revision);
      }else{
        setExpected(result.revision);setWithdraw(false);retry.current=null;
      }
    }catch{
      if(!controller.signal.aborted)setError("Response unavailable. Retry the same request or review the latest readings before editing.");
    }finally{
      request.current=null;
      if(!controller.signal.aborted)setPending(false);
    }
  }
  const output=view?.output;
  return <details className="rounded-xl border border-slate-700 p-3">
    <summary className="cursor-pointer text-cyan-200">Research measurement journal</summary>
    <p className="my-2">Entries are stored separately from the clinical chart. Open a saved research encounter for this patient or create one to group new readings.</p>
    <fieldset disabled={pending} className="min-w-0 space-y-3">
      <button type="button" className={control} onClick={()=>void browse("streams")}>Find saved encounters</button>{" "}
      <button type="button" className={control} onClick={()=>void send("create")}>Create research encounter</button>
      {streams&&<section aria-label="Saved research encounters" className="space-y-2">
        {!streams.length&&<p>No encounters on this page.</p>}
        {streams.slice(0,5).map(s=><button type="button" key={s.encounter_id} className={control+" block w-full break-all text-left"}
          onClick={()=>reset(s.encounter_id)}>Open {new Date(s.created_at).toLocaleString()} · revision {s.revision} · {s.encounter_id}</button>)}
        {offset>0&&<button className={control} onClick={()=>void browse("streams",offset-5)}>Newer encounters</button>}
        {streams.length>5&&<button className={control} onClick={()=>void browse("streams",offset+5)}>Older encounters</button>}
      </section>}
      <label className="grid gap-1">Research encounter ID
        <input className={control+" min-w-0"} autoComplete="off" value={id} onChange={e=>reset(e.target.value.trim())}/></label>
      {journalId.test(id)&&<>
        <label className="grid gap-1">Journal measurement
          <select className={control+" min-w-0 w-full"} value={indicator} onChange={e=>{setIndicator(e.target.value);setView(undefined);setWithdraw(false);}}>
            {indicators.map(([key,label])=><option key={key} value={key}>{label}</option>)}
          </select></label>
        <button type="button" className={control} onClick={()=>void send("replay")}>Review latest readings</button>
        <button type="button" className={control} onClick={()=>void send("replay",undefined,undefined,true)}>Compare trend assumptions</button>
        <button type="button" className={control} onClick={()=>void browse("changes")}>Revision history</button>
        <button type="button" className={control} onClick={()=>void browse("evidence")}>Evidence inventory</button>
        {evidence&&<section aria-label="Research encounter evidence" className="rounded-lg bg-slate-950 p-3 space-y-2">
          <p>Research revision {evidence.revision} · Evidence through {evidence.as_of}</p>
          {Object.entries(evidence.modalities).map(([name,row])=><p key={name}>{name}: {row.count} accepted, {row.withheld} withheld</p>)}
          <p>{evidence.withdrawn} withdrawn · {evidence.superseded} superseded revisions</p>
          <p>Counts cover this research stream. Missing modalities have no linked evidence. Fusion remains unavailable.</p>
        </section>}
        {changes&&<section aria-label="Journal revisions" className="space-y-2">
          {!changes.length&&<p>No revisions in this encounter.</p>}
          {changes.slice(0,5).map(r=><div key={r.revision} className="break-words rounded-lg bg-slate-950 p-2">
            <p>Revision {r.revision} · {r.indicator} · {r.value==null?"Withdrawn":r.value+" "+r.unit}</p>
            <p>Source {r.source} · Reference {r.reference}</p>
            <p>Measured {r.measured} · Recorded {r.recorded} · Accepted {r.accepted_at}</p>
            <button type="button" className={control} onClick={()=>void send("replay",undefined,r)}>Replay through revision {r.revision}</button>
          </div>)}
          {changes.length>5&&<button className={control} onClick={()=>void browse("changes",changes[4].revision)}>Earlier revisions</button>}
        </section>}
        <form className="grid gap-2" onSubmit={e=>{e.preventDefault();void send("replay",new FormData(e.currentTarget));}}>
          <label className="grid gap-1">Historical cutoff (UTC)<input type="datetime-local" step="1" className={control+" min-w-0 w-full"} name="cutoff" required/></label>
          <button className={control}>Replay at cutoff</button>
        </form>
        {expected!=null&&<form className="grid gap-2" key={id+indicator+expected} autoComplete="off" onSubmit={e=>{e.preventDefault();void send("write",new FormData(e.currentTarget));}}>
          <p role="status">Current revision {expected}</p>
          <p>Use the same source and reference for a correction or withdrawal. Use a new reference for a new reading. Earlier revisions stay available.</p>
          <label className="grid gap-1">Measurement source<input name="source" className={control+" min-w-0"} required maxLength={100}/></label>
          <label className="grid gap-1">Reading reference<input name="reference" className={control+" min-w-0"} required maxLength={100}/></label>
          <label className="grid gap-1">Measurement time (UTC)<input type="datetime-local" step="1" name="measured" className={control+" min-w-0 w-full"} required/></label>
          <label><input type="checkbox" checked={withdraw} onChange={e=>setWithdraw(e.target.checked)}/> Withdraw this reference</label>
          {!withdraw&&<label className="grid gap-1">Recorded value ({unit})<input name="value" type="number" step="any" className={control+" min-w-0"} required/></label>}
          <button className={control}>{withdraw?"Confirm withdrawal":"Add or correct reading"}</button>
        </form>}
      </>}
    </fieldset>
    {error&&<p role="alert" className="text-amber-200">{error}</p>}
    {pending&&<p role="status">Updating journal…</p>}
    {view&&output&&<section aria-label="Journal replay" className="mt-3 space-y-2 break-words">
      <h4>Research revision {view.revision} · {output.history.length} readings</h4>
      <p>Through {output.evidence?.cutoff}. Review latest readings before editing a historical snapshot.</p>
      <ol className="max-h-48 overflow-auto">{output.history.map((h,i)=><li key={i}>{h.measured_at} · {h.value} {output.unit}</li>)}</ol>
      {output.evidence?.personal_baseline&&<p>Prior mean {+output.evidence.personal_baseline.prior_mean.toFixed(3)} {output.unit}
        {output.evidence.personal_baseline.baseline_change_percent!=null&&" · Latest change from prior mean "+Number(output.evidence.personal_baseline.baseline_change_percent.toFixed(2))+"%"}
        {output.evidence.personal_baseline.outside_prior_range&&" · Outside earlier observed range"}</p>}
      {output.reason?<p>Projection unavailable · {output.reason}</p>:<p>Projected trend with uncalibrated illustrative ranges</p>}
      {output.baseline.points.map(p=><p key={p.date}>{p.date} · {p.estimate} {output.unit} ({p.illustrative_lower} – {p.illustrative_upper})</p>)}
      {view.comparisons?.map(item=><p key={item.multiplier}>Trend multiplier {item.multiplier} · {item.reason||(
        item.difference==null?"Comparison unavailable":`Final change from baseline ${item.difference} ${output.unit}`)}</p>)}
      <p>{output.disclaimer}</p>
      {view.provenance&&<details>
        <summary className="cursor-pointer">Research snapshot provenance</summary>
        <p>Journal SHA-256 {view.provenance.journal_sha256}</p>
        <p>Configuration SHA-256 {view.provenance.configuration_sha256}</p>
        <button type="button" className={control} onClick={()=>{
          const url=URL.createObjectURL(new Blob([JSON.stringify(view,null,2)],{type:"application/json"}));
          const link=document.createElement("a");
          link.href=url;link.download="research-journal-snapshot.json";link.click();
          setTimeout(()=>URL.revokeObjectURL(url),1000);
        }}>Export research snapshot</button>
      </details>}
    </section>}
  </details>;
}

export default function TwinSimulator({patientId,name}:{patientId:string;name?:string}){
  const url=apiUrl+"/digital-twin/"+encodeURIComponent(patientId)+"/experimental-simulation";
  const [indicator,setIndicator]=useState("egfr");
  const [run,setRun]=useState<Run>();
  const [rows,setRows]=useState<Summary[]>([]);
  const [offset,setOffset]=useState(0);
  const [revision,refresh]=useState(0);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [loading,setLoading]=useState(true);
  const active=useRef<AbortController|null>(null);
  const [open,setOpen]=useState(false);
  useEffect(()=>{setBusy(false);return ()=>active.current?.abort();},[url,indicator,open]);
  useEffect(()=>{
    if(!open)return;
    const controller=new AbortController();
    setLoading(true);setRows([]);
    apiFetch(url+"?indicator="+indicator+"&limit=6&offset="+offset,{signal:controller.signal})
      .then(async res=>{
        if(!res.ok)throw Error();
        const data=await res.json();
        if(!controller.signal.aborted)setRows(data);
      }).catch(()=>{if(!controller.signal.aborted){setRun(undefined);setError("History unavailable. Check access and retry.");}})
      .finally(()=>{if(!controller.signal.aborted)setLoading(false);});
    return ()=>controller.abort();
  },[url,indicator,offset,revision,open]);

  async function load(id:string,config?:Config){
    const request=new AbortController();active.current?.abort();active.current=request;
    setBusy(true);setError("");setRun(undefined);
    try{
      const res=await apiFetch(url+id,config?{signal:request.signal,method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(config)}:{signal:request.signal});
      if(!res.ok)throw Error();
      const data=await res.json();if(request.signal.aborted)return;setRun(data);
      if(config){setOffset(0);refresh(n=>n+1);}
    }catch{if(request.signal.aborted)return;setRows([]);setError("Run unavailable. Verify access, connection and input limits.");}
    finally{if(!request.signal.aborted)setBusy(false);}
  }

  return <details id="review-trends" className="min-w-0 rounded-2xl border border-cyan-900 bg-slate-900 p-5 text-sm text-slate-100" onToggle={e=>{
    setOpen(e.currentTarget.open);
    if(!e.currentTarget.open){
      setRun(undefined);setRows([]);setLoading(true);setError("");
    }
  }}>
    <summary className="cursor-pointer text-lg font-semibold">Digital twin · Experimental trends</summary>
    <div className="mt-4 space-y-4">
      <p>Research only · {name || "Selected patient"} · Uses dated twin measurements. Each comparison saves a snapshot, including insufficient data.</p>
      <Anatomy/>
      {open&&<ResearchJournal key={patientId} patientId={patientId}/>}
      <form onSubmit={e=>{e.preventDefault();const data=new FormData(e.currentTarget);
        void load("",{indicator,horizon_days:Number(data.get("days")),step_days:Number(data.get("step")),slope_multiplier:Number(data.get("factor"))});}}>
        <fieldset disabled={busy} className="grid gap-3 sm:grid-cols-2">
          <label className="grid gap-1">Indicator<select aria-label="Indicator" className={control+" min-w-0 w-full"} value={indicator} onChange={e=>{setIndicator(e.target.value);setRun(undefined);setOffset(0);setRows([]);setError("");}}>
            {indicators.map(([key,label,unit])=><option key={key} value={key}>{label} ({unit})</option>)}</select></label>
          <label className="grid gap-1">Horizon<select className={control} name="days" defaultValue="90">{[30,60,90,180,365].map(n=><option key={n} value={n}>{n} days</option>)}</select></label>
          <label className="grid gap-1">Step in days<input className={control} name="step" type="number" min="1" max="90" required defaultValue="30"/></label>
          <label className="grid gap-1">Trend multiplier<input className={control} name="factor" type="number" min=".5" max="1.5" step=".01" required defaultValue="1.2"/></label>
          <button className="rounded-lg bg-cyan-300 p-2 font-semibold text-slate-950" disabled={loading}>{busy?"Loading…":"Compare and save"}</button>
        </fieldset>
      </form>
      {error && <p role="alert">{error} <button className="underline" onClick={()=>{setError("");refresh(n=>n+1);}}>Retry history</button></p>}
      {open && !loading && run && <Comparison key={run.simulation_id} run={run}/>}
      <h3 className="font-semibold">Saved comparisons · newest first</h3>
      {loading?<p>Loading history…</p>:!rows.length&&!error?<p>No comparisons on this page.</p>:rows.slice(0,5).map(r=>
        <button key={r.simulation_id} disabled={busy} className="block w-full rounded-lg bg-slate-800 p-2 text-left" onClick={()=>load("/"+r.simulation_id)}>
          {new Date(r.created_at).toLocaleString()} · {r.configuration.horizon_days} days · {r.configuration.slope_multiplier}× · {r.status.replaceAll("_"," ")}</button>)}
      <div className="flex gap-2"><button className={control} disabled={loading||busy||!offset} onClick={()=>setOffset(offset-5)}>Newer</button>
        <button className={control} disabled={loading||busy||rows.length<6} onClick={()=>setOffset(offset+5)}>Older</button></div>
    </div>
  </details>;
}

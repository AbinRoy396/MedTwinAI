"use client";
import {useEffect,useRef,useState} from "react";

const organs=[
  ["Lungs","Oxygen saturation and respiratory rate","Upper chest, on either side of the heart."],
  ["Heart","Systolic pressure and LDL cholesterol","Between the lungs, extending to the person's left."],
  ["Liver","ALT, AST and bilirubin","Upper right abdomen, below the diaphragm."],
  ["Kidneys","Estimated glomerular filtration rate","Toward the back, on either side of the spine."],
];
// Orthographic surface samples. Depth is recomputed for each viewing angle.
const ring=Array.from({length:185},(_,k)=>{
  const u=2*Math.PI*k/185;
  return [Math.cos(u),Math.sin(u)];
});
function draw(canvas:HTMLCanvasElement,angle:number,selected:number,scale:number){
  const ctx=canvas.getContext("2d");
  if(!ctx)return;
  const size=canvas.width,frame=ctx.createImageData(size,size);
  const depth=new Float32Array(size*size).fill(-Infinity);
  const c=Math.cos(angle*Math.PI/180),s=Math.sin(angle*Math.PI/180);
  function volume(id:number,x:number,y:number,z:number,rx:number,ry:number,rz:number,tilt=0){
    const active=id===selected,ct=Math.cos(tilt),st=Math.sin(tilt);
    for(let j=0;j<=110;j++){
      const v=Math.PI*j/110,ny=Math.cos(v),r=Math.sin(v);
      for(let k=0;k<185;k++){
        const nx=r*ring[k][0],nz=r*ring[k][1];
        const taper=id===0?1+.27*ny:id===1?1-.32*ny:1;
        const a=rx*nx*taper,b=ry*ny;
        const X=x+a*ct-b*st,Y=y+a*st+b*ct,Z=z+rz*nz;
        const d=Z*c-X*s;
        const ix=Math.round(size/2+scale*(X*c+Z*s)),iy=Math.round(size/2+scale*Y);
        const shade=.61+.33*(nz*c-nx*s)-.21*ny-.1*(nx*c+nz*s);
        for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){
          if(ix+dx<0||ix+dx>=size||iy+dy<0||iy+dy>=size)continue;
          const t=(iy+dy)*size+ix+dx;
          if(d<=depth[t])continue;
          depth[t]=d;
          const palette=active?[62,233,213]:id===-1?[55,82,106]:[124,153,185];
          for(let q=0;q<3;q++)frame.data[4*t+q]=palette[q]*shade;
          frame.data[4*t+3]=255;
        }
      }
    }
  }
  volume(-1,0,-154,0,13,57,13);
  for(const sign of [-1,1]){
    volume(-1,sign*25,-113,0,39,7,7,sign*.55);
    volume(0,sign*60,-87,-4,44,78,47,sign*-.13);
    volume(3,sign*53,92,-46,26,47,23,sign*.23);
  }
  volume(1,17,-46,52,33,44,29,-.42);
  volume(2,-38,28,41,68,34,37,-.19);
  ctx.putImageData(frame,0,0);
}

export default function Anatomy(){
  const ref=useRef<HTMLCanvasElement>(null);
  const [angle,setAngle]=useState(0);
  const [zoom,setZoom]=useState(100);
  const [selected,choose]=useState(0);
  const [show,toggle]=useState(false);
  useEffect(()=>{
    if(!show)return;
    const id=requestAnimationFrame(()=>{if(ref.current)draw(ref.current,angle,selected,zoom/100);});
    return ()=>cancelAnimationFrame(id);
  },[show,angle,selected,zoom]);
  return <details className="rounded-xl border border-slate-700 bg-slate-950 p-4" onToggle={e=>toggle(e.currentTarget.open)}>
    <summary className="cursor-pointer font-semibold text-cyan-200">Explore anatomy · 3D reference</summary>
    <p className="mt-2 text-xs text-slate-300">Illustrative anatomy only. Colors mark your selection. No patient images or disease estimates are used.</p>
    <div className="grid items-center gap-4 md:grid-cols-2">
      <div>
        <canvas aria-label="Rotating diagram of the chest and upper abdomen" role="img" className="mx-auto w-full max-w-72" width={440} height={440} ref={ref}/>
        <label className="grid gap-2">Zoom {zoom}%
          <input aria-label="Anatomy zoom" type="range" min={75} max={150} step={5}
            value={zoom} aria-valuetext={zoom+" percent"} onChange={e=>setZoom(Number(e.target.value))}/>
        </label>
        <label className="grid gap-2">Rotation in degrees
          <input type="range" min={-180} max={180} step={5} value={angle} aria-valuetext={angle+" degrees"} onChange={e=>setAngle(Number(e.target.value))}/>
        </label>
        <div className="mt-2 flex flex-wrap justify-between"><button onClick={()=>setAngle(0)}>Front view</button><output>{angle}°</output><button onClick={()=>setAngle(180)}>Back view</button></div>
      </div>
      <div><div className="grid grid-cols-2 gap-2">{organs.map(([label],i)=>
        <button key={label} aria-pressed={i===selected} onClick={()=>choose(i)}
          className={"rounded-lg border p-2 "+(i===selected?"border-teal-300 bg-teal-900":"border-slate-600")}>{label}</button>)}</div>
        <div aria-live="polite" className="mt-4 space-y-2">
          <h4 className="text-xl font-semibold">{organs[selected][0]}</h4>
          <p>{organs[selected][2]}</p>
          <p className="text-xs uppercase tracking-wider text-teal-200">Related chart indicators</p>
          <p>{organs[selected][1]}</p>
        </div>
      </div>
    </div>
  </details>;
}

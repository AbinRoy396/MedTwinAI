"""Synthetic rolling evaluation with identical eligible origins."""
import json
import time
from pathlib import Path
import numpy as np
from scripts.evaluate_twin import records
from app.research_longitudinal import damped_trend


def run():
    start=time.monotonic()
    result={}
    for h in [1,3]:
        rows=[]
        total=0
        for k in range(12):
            data=records("egfr",k)
            for i,x in data.items():
                if i+h not in data:
                    continue
                total+=1
                fit=damped_trend(data.values(),x.measured_at,30*h)
                if not fit:
                    continue
                truth=data[i+h].value
                rows.append([k,x.value-truth,fit["value"]-truth])
        errors=np.array(rows)
        groups=np.array([[len(part),*np.abs(part[:,1:]).sum(0)]
                         for k in range(12) for part in [errors[errors[:,0]==k]]])
        boot=groups[np.random.default_rng(330).integers(12,size=(5000,12))].sum(1)
        result[str(30*h)]=dict(n=len(rows),eligible_origins=total,
            mae=np.abs(errors[:,1:]).mean(0).tolist(),rmse=np.sqrt((errors[:,1:]**2).mean(0)).tolist(),
            ci=np.quantile((boot[:,2]-boot[:,1])/boot[:,0],[.025,.975]).tolist())
    result["seconds"]=time.monotonic()-start
    with Path("ai/evaluation/v33/twin.json").open("x") as out:
        json.dump(result,out,indent=2)


if __name__=="__main__":
    run()

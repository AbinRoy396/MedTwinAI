"""Development scenarios only. Absolute error differences resample whole profiles."""
import numpy as np
from app.research_state import horizons
from scripts.evaluate_twin import records
from scripts.v35_horizon import save


def evaluate():
    results={}
    for h in (1,2,3,6):
        errors=[]
        possible=0
        for k in range(12):
            data=records("egfr",k)
            for i,x in data.items():
                if i+h not in data:
                    continue
                possible+=1
                r=horizons(data.values(),x.measured_at)
                if not r or r["estimates"][30*h] is None:
                    continue
                y=data[i+h].value
                errors.append([k,x.value-y,r["state"]["level"]-y,r["estimates"][30*h]-y])
        e=np.array(errors)
        profiles=np.array([[len(z),*np.abs(z[:,1:]).sum(0)] for k in range(12) for z in [e[e[:,0]==k]]])
        boot=profiles[np.random.default_rng(370).integers(12,size=(5000,12))].sum(1)
        results[str(30*h)]=dict(n=len(e),possible=possible,mae=np.abs(e[:,1:]).mean(0),
            rmse=np.sqrt(np.mean(e[:,1:]**2,axis=0)),bias=e[:,1:].mean(0),
            delta_interval=np.quantile((boot[:,3]-boot[:,1])/boot[:,0],[.025,.975]))
    save("v37","forecast",results)


if __name__=="__main__":
    evaluate()

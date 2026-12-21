"""Rolling-origin engineering benchmark on existing synthetic fixtures only."""
from pathlib import Path
from statistics import mean
import json
from scripts.evaluate_twin import records
from app.research_longitudinal import local_level


def run():
    result={}
    for h in (1,3):
        errors=[]
        for k in range(12):
            data=records("egfr",k)
            for i,x in data.items():
                if i+h not in data:
                    continue
                fit=local_level(data.values(),x.measured_at)
                if fit is None:
                    continue
                truth=data[i+h].value
                errors.append((abs(x.value-truth),abs(fit["level"]-truth)))
        result[str(30*h)] = dict(n=len(errors),last_mae=mean(x for x,_ in errors),
                                 filter_mae=mean(y for _,y in errors))
    return result


if __name__=="__main__":
    Path("ai/evaluation/v32/twin.json").write_text(json.dumps(run(),indent=2)+"\n")

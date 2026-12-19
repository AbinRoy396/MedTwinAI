"""Fixed research schema. Unknown measurements remain missing until fitted preprocessing."""
import math

NAMES = {"stroke":["age","survey_sex","bmi","hypertension"],
         "sepsis":["age","HR","O2Sat","Temp","SBP","Resp"]}
RANGE = {"age":(18,110),"survey_sex":(1,2),"bmi":(10,100),"hypertension":(0,1),
         "HR":(10,300),"O2Sat":(1,100),"Temp":(25,45),"SBP":(25,300),"Resp":(1,100)}
UNITS = {"HR":"bpm","O2Sat":"%","Temp":"C","SBP":"mmHg","Resp":"breaths/min"}


def supported(name,x):
    return math.isfinite(x) and RANGE[name][0]<=x<=RANGE[name][1]


def window(age, hours, width=6):
    if len(hours)!=6 or width not in (3,6):
        raise ValueError("Six consecutive bins required")
    features = [age]
    for key in NAMES["sepsis"][1:]:
        xs = [h[key] for h in hours[-width:] if h.get(key) is not None]
        if any(not supported(key,x) for x in xs):
            raise ValueError("Unsupported measurement")
        features.append(sum(xs)/len(xs) if xs else None)
    return features


def sufficient(hours):
    return all(sum(h.get(k) is not None for h in hours)>=2 for k in ("HR","Resp"))

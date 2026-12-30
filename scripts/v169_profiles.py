"""Secondary stress comparisons on exposed holdouts. Validation-only cutoff selection."""
import numpy as np
import joblib
import torch
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import make_pipeline
from scripts import v163 as b
from scripts.v169_recovery import ROOT,save,v,LIMIT,ExtraTreesClassifier,threadpool_limits


def trial(i,model,parts):
    (x,y),(a,t),(z,u)=parts
    model.fit(x,y)
    p=model.predict_proba(a)[:,1]
    def rank(c):
        return min(np.mean(p[t==1]>=c)-LIMIT[i][0],np.mean(p[t==0]<c)-LIMIT[i][1])
    cut=max(np.arange(1,100)/100,key=rank)
    path=ROOT/f"profile_{i}.joblib"
    joblib.dump(dict(model=model,threshold=cut),path)
    h=v.sha(path)
    obj=v.verified(path,h)
    return dict(sha256=h,train=len(y),validation=v.score(t,p,cut,"row"),
                exposed_test=v.score(u,b.positive(obj,z),cut,"row"),patient_keys=False)


def run():
    f,c,_,g=b.load_task("diabetes_529",b.BASE/"MedTwinAI-phase21/data")
    a,d,t=b.split_task("diabetes_529",f,c,g)
    parts=[]
    for ix in (a,d,t):
        sub=f.iloc[ix].drop_duplicates(c)
        parts.append((sub[c],sub.target.to_numpy()))
    model=make_pipeline(ColumnTransformer([("cat",OneHotEncoder(handle_unknown="ignore"),c[1:])],
        remainder="passthrough"),ExtraTreesClassifier(n_estimators=300,random_state=169,
            class_weight="balanced",n_jobs=1))
    result={23:trial(23,model,parts)}
    splits,_=b.cxr_parts(np.load(b.D/"pneumoniamnist.npz"))
    parts=[]
    for name in ("train","val","test"):
        x,y=splits[name]
        x=x.reshape(len(y),-1)
        _,idx,n=np.unique(x,axis=0,return_index=True,return_counts=True)
        keep=idx[n==1]
        parts.append((x[keep],y[keep]))
    result[25]=trial(25,ExtraTreesClassifier(n_estimators=200,min_samples_leaf=3,
        class_weight="balanced",random_state=169,n_jobs=1),parts)
    save("profile_trials",result)


if __name__=="__main__":
    with threadpool_limits(1):
        run()

"""Leave one previously exposed UCI site out. Not an independent confirmation."""
from pathlib import Path
import json
import tempfile
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from ai.train_heart_benchmark import load_site, SITES, FEATURES, NUMERIC, CATEGORICAL
from scripts.v32_tabular import models
from scripts.v32_stats import report


def run():
    result={}
    data={}
    for site in SITES:
        x,meta=load_site(site,local=Path(tempfile.gettempdir())/"medtwin-eval-sources"/f"processed.{site}.data")
        x[FEATURES]=x[FEATURES].astype(float)
        data[site]=x
        result[site]=dict(source=meta,missing=x[FEATURES].isna().mean().to_dict())
    for site,test in data.items():
        train=pd.concat([x for k,x in data.items() if k!=site])
        keys=lambda x:pd.util.hash_pandas_object(x[FEATURES],index=False)
        groups=keys(test)
        overlap=keys(train).isin(groups)
        train=train[~overlap]
        result[site]["excluded_training"]=int(overlap.sum())
        probs=[]
        for name,m in zip(["logistic","forest","boost"],models()):
            features=ColumnTransformer([
                ("numeric",SimpleImputer(strategy="median",add_indicator=True),NUMERIC),
                ("categorical",OneHotEncoder(handle_unknown="ignore",sparse_output=False),CATEGORICAL)])
            pipe=make_pipeline(features,m)
            pipe.fit(train[FEATURES],train.target)
            p=pipe.predict_proba(test[FEATURES])[:,1]
            probs.append(p)
            result[site][name]=report(test.target,p,groups.to_numpy())
        result[site]["mean"]=report(test.target,np.mean(probs,axis=0),groups.to_numpy())
    with Path("ai/evaluation/v32/sites.json").open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False,default=lambda v:v.tolist())


if __name__=="__main__":
    with threadpool_limits(1):
        run()

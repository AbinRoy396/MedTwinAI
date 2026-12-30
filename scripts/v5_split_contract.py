"""Grouped development fold validation without inspecting outcome values outside the split."""
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold


def validate(y, groups, partitions):
    y,groups=np.asarray(y),np.asarray(groups)
    if y.ndim != 1 or groups.shape != y.shape or not len(y) or np.any(pd.isna(groups)) or set(y)!={0,1}:
        raise ValueError("invalid grouped cohort")
    seen=np.zeros(len(y),dtype=int)
    partitions=list(partitions)
    for train,test in partitions:
        train,test=np.asarray(train),np.asarray(test)
        if any(v.ndim!=1 or v.dtype.kind not in "iu" or not len(v) or
               len(np.unique(v))!=len(v) or np.any((v<0)|(v>=len(y))) for v in (train,test)):
            raise ValueError("invalid fold indices")
        if len(train)+len(test)!=len(y) or np.intersect1d(train,test).size or set(groups[train]) & set(groups[test]):
            raise ValueError("overlapping or incomplete grouped fold")
        if set(y[train])!={0,1} or set(y[test])!={0,1}:
            raise ValueError("class absent from fold")
        seen[test]+=1
    if not np.all(seen==1):
        raise ValueError("incomplete or repeated out-of-fold coverage")
    return partitions


def grouped_folds(y,groups,count,seed):
    y,groups=np.asarray(y),np.asarray(groups)
    if y.ndim!=1 or groups.shape!=y.shape or not len(y) or np.any(pd.isna(groups)):
        raise ValueError("invalid grouped cohort")
    return validate(y,groups,StratifiedGroupKFold(count,shuffle=True,random_state=seed).split(y,y,groups))

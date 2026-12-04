# Phase 26 stroke task validity

The public research model ID is `stroke_status_research_v1`. The response task is `prior_stroke_status_classification`. It uses four NHANES survey inputs and the Phase 25 model, including its numeric imputation, categorical mappings and cutoff. The checked synthetic HTTP response returned a benchmark score without creating a prediction or chart entry.

NHANES reports whether a respondent has ever been told they had a stroke. Relative timing of covariates, future follow-up, incident stroke adjudication and censoring are unavailable. The adapter returns neither a future horizon nor a clinical probability. `future_stroke_risk_research_v1` remains unavailable, pending an authorized longitudinal cohort.

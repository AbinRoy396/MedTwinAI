# V3.1 dataset register

Public source review used the publisher pages below. Only the CDC files were acquired for a new quantitative analysis. No restricted records were opened.

- CDC August 2021 to August 2023 [medical conditions](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/MCQ_L.htm), [blood pressure questionnaire](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BPQ_L.htm), [demographics](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm) and [body measures](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BMX_L.htm). MCQ160F records reported history. [Hashes and results](../ai/evaluation/v31/survey.json) mark the cycle exposed.
- [MIMIC-IV-ECG](https://physionet.org/content/mimic-iv-ecg/1.0/) needs an independently reviewed mapping to the exact label set. [PhysioNet access](https://physionet.org/about/faqs/) cannot establish local authorization for MIMIC-IV or eICU critical-care records. A timed endpoint and lawful access are prerequisites.
- [VinDr-PCXR](https://physionet.org/content/vindr-pcxr/1.0.0/) remains isolated. No download status inferred. [CheXpert](https://stanfordmlgroup.github.io/competitions/chexpert/) uncertain findings need a locked mapping. NIH report-derived labels cannot substitute for adjudicated pediatric pneumonia controls.
- [UCI 857](https://archive.ics.uci.edu/dataset/857/risk%2Bfactor%2Bprediction%2Bof%2Bchroni) has 200 records. This is below the combined 385 planned for the kidney panel even before field and linkage checks. [OpenML 37](https://www.openml.org/search?id=37&sort=runs&status=active&type=data) is the exposed diabetes source. Repackaging does not reset exposure.

See [prior register](V25_DATASET_REGISTER.md) and [eligibility decisions](V31_INDEPENDENT_VALIDATION.md).

# Phase 25 stroke-status dataset

Kaggle's official metadata endpoint returned version 1 and the license text `Data files © Original Authors`. This is not a grant from the original data rights holders. No Kaggle data was downloaded. No local copy or configured Kaggle credential was found. Credential availability would not resolve the rights issue.

The suitable open alternative is CDC/NCHS NHANES 2017–2018 public-use data. Pre-acquisition plan: download MCQ, DEMO, BMX and BPQ XPT files only, maximum 10 MB total, into `D:/MedTwinAI-phase25/data/stroke`. Use study ID only to join components and partition respondents. Use the official MCQ160F yes/no answer to the question about ever having been told of a stroke. Drop uncertain answers. This is cross-sectional, self-reported status. Follow the NCHS public-use agreement, including statistical/research use and no re-identification.

[Kaggle source](https://www.kaggle.com/datasets/fedesoriano/stroke-prediction-dataset) · [CDC MCQ documentation](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/MCQ_J.htm) · [NCHS data-use terms](https://www.cdc.gov/nchs/policy/data-user-agreement.html)

Provider HEAD responses showed a combined 10,844,080 bytes across the four files. The first attempt stopped on the size guard before acquisition. The revised cap is 12 MB total and 6 MB per file, within the authorized budget.

## Verified acquisition

Downloaded December 4, 2026. Total 10,844,080 bytes from CDC. Directory `D:/MedTwinAI-phase25/data/stroke`.

| XPT component | Bytes | Rows | SHA-256 |
| --- | ---: | ---: | --- |
| MCQ_J | 5,420,800 | 8,897 | `79c50c805a377fcd61d44fae8b86a16af0a5741f8b1aeebda918d7d743c68f98` |
| DEMO_J | 3,412,720 | 9,254 | `c0b46e0345ea19404928656277c8b0d10b0cca348a9b2fe4fc3c67e8b7ee73ec` |
| BMX_J | 1,466,000 | 8,704 | `8d675e42d8826ac98714b2c3dd4c5138a5e353fb4424f7eff5e6db4a01ce838a` |
| BPQ_J | 544,560 | 6,161 | `63cfe1c331a1e7d3534328ac86312a21ffee3e01aa189bc1f74d06855239e5aa` |

The merged, eligible cohort is 5,559 adults, 273 positive and 5,286 negative. Model columns are survey age, measured BMI, survey gender category, and self-reported high blood pressure. BMI is missing for 394 eligible people and blood pressure history for 10 after allowed codes are checked. Each SEQN is unique in its component, removed from features, and retained only in the local split manifest. No population prevalence estimate is claimed.

To reproduce the acquisition, run the following from PowerShell after reviewing the CDC terms:

```powershell
$destination = 'D:/MedTwinAI-phase25/data/stroke'
foreach ($component in 'MCQ_J','DEMO_J','BMX_J','BPQ_J') {
    $url = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/$component.XPT"
    curl.exe --fail --location --max-time 60 --max-filesize 6000000 $url -o "$destination/$component.xpt"
    if ($LASTEXITCODE) { throw "Download failed for $component" }
}
```

Compare the file checksums against the acquisition table before running the experiment.

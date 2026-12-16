# Independent evidence and acquisition

[Reconstructed profile manifests](../ai/evaluation/v169/dataset_provenance.json) · [New source fingerprints](../ai/evaluation/v169/source_search.json)

The private split reconstructions exactly matched v168, including partition digests. All six qualifying tests have been inspected. No verified identity crosswalk was recovered. Equal measurements do not establish identical people and distinct measurements do not exclude repeat patients.

| Original | Profile evidence | External compatibility and request |
|---|---|---|
| 2 public CKD | UCI 336 train 300, test 100 | [UCI 857](https://archive.ics.uci.edu/dataset/857/) downloaded, 200 rows. Grouped age and lab values cannot reproduce continuous inputs. Exclude stage, affected, class and filtration-derived fields. Request original patient keys or a new 24-feature renal panel |
| 5 public diabetes | OpenML 37 train 576, test 192 | Require the eight Pima inputs including pedigree score, pregnancy count, skin thickness and insulin in matched units. The survey data acquired here lack that contract. Obtain subject mapping from the source steward |
| 8 heart benchmark | UCI 45 Cleveland 303 and Hungarian 293, one repeated test profile | [UCI 412](https://archive.ics.uci.edu/dataset/412/z) CSV request failed. ZIP succeeded, 303 records. Missing total cholesterol and equivalent resting ECG category. Obtain independent keyed angiography data with all seven features |
| 16 public pneumonia | 4708 / 524 / 624, eight identical train-validation images and three repeated test images | Obtain source patient, study and image crosswalk for PneumoniaMNIST and independent pediatric imaging. CheXpert findings and populations differ |
| 22 Phase22 CKD | 200 / 100 / 100 from the same 336 dataset | Require keyed hospital source partitions or new linked cases as for 2 |
| 24 Phase22 ILPD | 284 / 143 / 143, zero shared exact profiles | [UCI 571](https://archive.ics.uci.edu/dataset/571/hcv+data) acquired, 615 rows. HCV categories, no matching direct bilirubin or A/G ratio. Obtain patient-linked ILPD-equivalent laboratory measurements and reference diagnoses |

The 2005–06 [NHANES questionnaire](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2005/DataFiles/MCQ_D.htm) supplied reported stroke history. DEMO, BMX, BPQ and MCQ were pinned and linked one-to-one by SEQN. Examined respondents aged 20–80 with definitive yes/no answers were included. No key intersection against the two original training cycles. No permanent cross-cycle person linkage and no incident endpoint. The new ECG archive is detailed separately.

## Outstanding source requests

No compatible, authorized target cohort was obtained for any of the following eight contracts. Keep all blocked. For each request obtain data-steward approval, purpose and retention terms, a stable pseudonymous patient key, sites and acquisition dates, a data dictionary, label adjudication protocol and training exclusions. Keep identifiable linkages at the contributing institution.

* **6 ECG**. Recover the five-label training manifest, exact preprocessing and independently labeled NORM, MI, STTC, CD and HYP records. Neither binary classifications nor CPSC rhythm codes establish these labels.
* **7 fusion**. Link ECG, CXR, structured predictors and adjudicated outcomes by patient and encounter with valid acquisition windows. Never pair by row order.
* **12 ADR**. Request documented exposure, dose, timing, graded adverse events, negative controls and equivalent observation time. [OpenFDA reports](https://open.fda.gov/apis/drug/event/) cannot supply a reliable denominator or adjudication alone.
* **13 DDI**. Request co-exposure intervals, separately reviewed interaction occurrence and severity, and negative pairs. Rule-generated severity is circular.
* **14 treatment response**. Request start and change dates, baseline status, medication context, prespecified response window, follow-up and censoring. Freeze inputs at treatment start.
* **15 pneumonia**. Link age, fever, cough, dyspnea, oxygen saturation, chest pain, smoking, immunocompromise, WBC and CRP at presentation to adjudicated outcomes. Image labels alone are insufficient.
* **17 sepsis**. Request six-hour event-free observation windows, hourly availability timestamps, history, verified clinical onset and complete next-six-hour follow-up. The static release has no verified horizon. Retrospective challenge hours are a separate endpoint.
* **18 stroke**. Request a verified stroke-free index, dated first incident stroke over a proposed one-year horizon, pre-index predictors, deaths, censoring and follow-up. The horizon requires clinical review.

## Authorized access paths

For [MIMIC-IV](https://physionet.org/content/mimiciv/3.1/) and applicable CXR or emergency modules, each researcher should register, request [PhysioNet credentialing](https://physionet.org/settings/profile/), supply identity, affiliation and reference details, submit the required CITI Data or Specimens Only training report for approval, then sign each applicable project agreement and follow its storage and sharing terms. Verify requirements in the [access FAQ](https://physionet.org/about/faqs/). Open waveforms do not convey access to linked clinical data. Approvals do not guarantee the needed adjudication.

For [CheXpert](https://stanfordmlgroup.github.io/competitions/chexpert/) use the Stanford AIMI dataset listing, sign in, request the appropriate training release, provide research purpose and affiliation and have an authorized person accept the applicable terms. Obtain any required local institutional review before use. For original patient mappings request de-identified split attestations directly from contributing custodians instead of attempting re-identification. No accounts, agreements, credential requests or institutional submissions were made.

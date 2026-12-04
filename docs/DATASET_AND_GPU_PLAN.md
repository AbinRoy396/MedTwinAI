# Phase 10 dataset and GPU plan

At the time this Phase 10 plan was written, no dataset or model weights had been downloaded and no training had
started. The later Phase 19 acquisitions and experiments are recorded below. Source pages establish the reported
access conditions and counts below. They do not constitute institutional permission or approval to redistribute data,
trained weights, or derivative records. Storage figures labeled budget are estimates including room for staging;
check the selected release manifest before provisioning.

| Priority and task | Official source, access and size evidence | Fit, limits and planning budget |
| --- | --- | --- |
| 1. CKD structured screening baseline | [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease), CC BY 4.0, 400 rows, 24 inputs, hospital cohort and CKD class. | Reproduce existing benchmark first. Assessment-time provenance is missing. CPU sufficient, budget <1 GB. |
| 1. Heart structured angiographic classification | [UCI Heart Disease](https://archive.ics.uci.edu/dataset/45/heart+disease), CC BY 4.0, 303 Cleveland instances and three additional sites. | Explicit seven-feature benchmark plus historical site checks. Outcome differs from future events. CPU sufficient, <1 GB. |
| 1. Liver structured disease classification | [UCI ILPD](https://archive.ics.uci.edu/dataset/225/ilpd), CC BY 4.0, 583 records, binary label. | Same-research-task reproduction is feasible. Study false negatives and seek an independent compatible cohort. CPU, <1 GB. |
| 1 after rights review. Diabetes | [OpenML 37](https://www.openml.org/search?id=37&sort=nr_of_likes&status=active&type=data), public listing and citation request, 768 records in the existing artifact report. Exact reuse license unresolved. | Pima adult-women cohort and OGTT requirements limit applicability. CPU, <1 GB. |
| 1. Lung 28×28 pneumonia baseline | [PneumoniaMNIST](https://medmnist.com/v1), CC BY 4.0 source terms, 4,708 train / 524 validation / 624 test pediatric images. | Best immediate imaging benchmark reproduction. Cannot establish full-resolution or adult performance. CPU, <1 GB. |
| 2. Heart ECG | [PTB-XL 1.0.3](https://physionet.org/content/ptb-xl/1.0.3/), open CC BY 4.0, 21,799 ECG records from 18,869 patients, multilabel statements and grouped folds. | First new imaging-adjacent experiment. Fix fold and sampling contracts before fitting. Budget 5–20 GB. Local GPU recommended for compact 1D CNN. |
| 2. Lung CXR | [NIH ChestX-ray14](https://nihcc.app.box.com/v/ChestXray-NIHCC) and [FDA count documentation](https://www.accessdata.fda.gov/CDRH510K/K221241.pdf#page=99), 112,120 images and 30,805 patients, report-mined labels. Publisher terms were not inspectable in this audit. | Candidate external benchmark after verifying rights, labels and patient separation. Budget 100–250 GB for archives/cache, GPU recommended; subset first. |
| 2. Lung CXR | [Stanford CheXpert](https://aimi.stanford.edu/datasets/chexpert-chest-x-rays), provider access agreement, 224,316 radiographs of 65,240 patients, report labels and uncertainty. | Candidate to reproduce optional CXR checkpoint with patient-grouped splits and explicit uncertain-label policy. Budget 30–100 GB for resized workflow; GPU recommended. |
| 3. Lung CXR and paired report | [MIMIC-CXR 2.1.0](https://physionet.org/content/mimic-cxr/2.1.0/), credentialing, training and DUA per provider, 377,110 radiographs / 227,835 studies, DICOM and reports. | Strong fit for scoped study–report association and external CXR work, subject to restrictions. Budget hundreds of GB for full DICOM and scratch. Approved secure compute and GPU recommended. |
| 3. Lung CT | [TCIA LIDC-IDRI](https://www.cancerimagingarchive.net/collection/lidc-idri/), CC BY 3.0, catalog lists 1,010 subjects and 133.15 GB image download. Radiologist nodule annotations. | Useful for nodule work only. Budget ≥200 GB with cache. GPU strongly recommended for 3D patches. |
| 3. Heart echo | [EchoNet-Dynamic](https://echonet.github.io/dynamic/), 10,030 112×112 videos, EF/volume/tracings, individual registration and personal noncommercial research terms. Check restrictions on sharing and derivatives. | Direct match to EF or LV segmentation only. Budget 20–60 GB, GPU strongly recommended for video. |
| 3. Heart MRI and CT | [ACDC](https://www.creatis.insa-lyon.fr/Challenge/acdc/databases.html), 150 cine MRI exams with chamber and class labels. [ASOCA](https://asoca.grand-challenge.org/Home/), UK Data Service access and 40 CCTA training cases with coronary masks. Verify exact terms for both planned exports. | Separate anatomy tasks, neither replaces ECG or the heart tabular model. Budget 10–60 GB per dataset; local 2D pilot, GPU strongly recommended for 3D. |
| 3. Kidney ultrasound | [Open Kidney Ultrasound](https://rsingla.ca/kidneyUS/), author access route and B-mode structure labels. Verify the exact release counts, rights and patient keys before acquiring. | Appropriate for kidney segmentation, not CKD diagnosis. Budget 1–5 GB, GPU recommended. |
| 3. Kidney CT and MRI | [KiTS23](https://kits-challenge.org/kits23/), 489 training + 110 challenge test cases, [data CC BY-NC-SA](https://github.com/neheller/kits23). [CHAOS](https://chaos.grand-challenge.org/Data/) provides healthy abdominal MRI anatomical labels. | KiTS is contrast CT tumor segmentation. CHAOS MRI is anatomy-focused. Neither supplies CKD labels. Budget 100–250 GB for KiTS and 10–60 GB for CHAOS. GPU strongly recommended for 3D. |
| 3. Liver CT / MRI | [LiTS original publication](https://pmc.ncbi.nlm.nih.gov/articles/PMC10631490/), 131 train + 70 test CT, CC BY-NC-SA reported. [MSD Task03](https://medicaldecathlon.com/) also reports 201 CTs and CC BY-SA 4.0. [CHAOS MRI](https://chaos.grand-challenge.org/Data/) covers anatomy. | LiTS and MSD overlap. Verify release-specific terms and do not use one as the other's external test without subject reconciliation. Budget 40–100 GB for CT plus cache. GPU strongly recommended for 3D. No liver ultrasound candidate was approved or fully verified. |
| 3. Sepsis | [PhysioNet 2019 Challenge](https://physionet.org/content/challenge-2019/1.0.0/), CC BY 4.0, 40,336 public training subjects and hourly labels. [MIMIC-IV](https://physionet.org/content/mimiciv/3.1/) is credentialed and requires approved cohort derivation. | First design an onset/time-window protocol and prevent future-feature leakage. Public challenge baseline CPU sufficient, budget 1–5 GB. MIMIC larger, access and temporal mapping pending. |
| 4. Incident stroke | [BioLINCC ARIC](https://biolincc.nhlbi.nih.gov/studies/aric/), controlled application and data agreement, stroke follow-up available. [Framingham access](https://www.framinghamheartstudy.org/fhs-for-researchers/data-available-overview/) is an alternate. Exact eligible count depends on endpoint/censoring. | Proper longitudinal stroke outcomes, unlike cross-sectional survey labels. Not ready for training, CPU baseline once approved, budget 1–10 GB for extracted tables. |

## Local hardware and plan

The original planning baseline used Windows smoke Python 3.12.10, repository Python 3.10.11, and a WSL runtime
that was then reported as Python 3.13. Current Phase 19 verification instead found WSL Python 3.10.12; it cannot
run backend code importing `enum.StrEnum`. The isolated Windows research environment uses Python 3.12.10 and
PyTorch 2.7.1+cpu. NVIDIA reports an **RTX 4050 Laptop GPU, 6,141 MiB VRAM, driver 621.24**, with
driver-advertised CUDA 13.5. A native 4 MiB driver allocation passed, but PyTorch CUDA is unavailable. Initial
workspace free space was about 137.2 GB and approximately 133.3 GB remained after bounded Phase 19 work. These
measurements do not imply capacity for the full CT/DICOM corpora.

- **CPU sufficient** for tabular benchmarks, 28×28 pneumonia, preprocessing checks, and a first sepsis/stroke
  baseline after cohort approval. Prefer the locked sklearn environment and deterministic runs.
- **GPU recommended** for PTB-XL and a scoped 2D chest X-ray or kidney ultrasound experiment. Qualify a matching
  Torch/torchvision installation in a separate research environment with a tensor-on-GPU smoke test, then verify
  existing manifest-approved imaging artifacts using synthetic fixtures. Try a frozen encoder, small batches,
  mixed precision and checkpointed fine tuning on the local 6 GB card.
- **GPU strongly recommended** for video and 3D patch segmentation. Prototype low-resolution 2D slices or cropped
  3D patches locally. Use institution-approved 16–24 GB or larger GPUs only when pilot VRAM/storage measurements
  justify them. Never send credentialed datasets to cloud systems outside provider and institution terms.
- **Not ready for training** where rights, labels, endpoint definitions, patient IDs, approved data handling or
  evaluation splits remain unresolved. Bind each run to source release, checksums, patient grouping, transforms,
  fixed seeds, dependency lock, metric configuration and an experiment run ID. Existing imaging training uses row
  splits that need replacement with patient grouping before a new comparison. Do not train from scratch for the presentation.

## Phase 19 environment and acquisitions

PTB-XL, CKD, ILPD and PneumoniaMNIST were acquired under the bounded research plan. Native CUDA allocation passed, but the CUDA wheel installation rejected a truncated payload; PyTorch CUDA is unavailable, so experiments ran on CPU. New CPU fits include CKD and ILPD tabular baselines, a small patient-grouped PTB-XL ECG subset, and a pediatric PneumoniaMNIST classifier. Kidney and liver CT transforms were exercised only on synthetic arrays; no real segmentation cohort was acquired. Diabetes, sepsis, and stroke training remain blocked by unresolved reuse terms, temporal cohort requirements, or controlled access. See the [GPU record](PHASE19_GPU_ENVIRONMENT.md), [dataset manifest](PHASE19_DATASET_MANIFEST.md), and [final report](PHASE19_FINAL_REPORT.md).

## Phase 21 verification addendum

The new isolated environment at `D:/MedTwinAI-phase21/venv` uses Python 3.12.10, PyTorch 2.12.0+cu132, torchvision 0.27.0+cu132, and CUDA runtime 13.2. CUDA tensor execution passed on the RTX 4050 Laptop GPU (driver 621.24, 6,141 MiB); this updates Phase 21 GPU readiness without rewriting the historical Phase 19 CPU-only result. A local CC BY 4.0 UCI Early Stage Diabetes dataset 529 CSV was acquired at 34,682 bytes; no other new dataset was downloaded. Two small image/signal fits used existing PTB-XL and pediatric PneumoniaMNIST subsets. They were run sequentially with peak allocations near 22 MiB each. Kidney and liver CT acquisition remains blocked pending access/size and patient-grouping checks. See the [Phase 21 GPU report](PHASE21_GPU_ENVIRONMENT.md), [dataset manifest](PHASE21_DATASET_MANIFEST.md), and [final report](PHASE21_FINAL_REPORT.md).

## Phase 22 verification addendum

The same isolated Python 3.12.10 / PyTorch 2.12.0+cu132 environment was reverified: CUDA available, finite synchronized tensor operation passed, and the post-cleanup allocation returned to the measured warmed baseline. The final disk sample had 119.15 GiB free on D: and 5.79 GiB on C:. No new candidate dataset was selected or acquired in this phase; any future permitted download should target D: and meet the stated acquisition limits. Existing UCI CKD, ILPD, UCI dataset 529, PTB-XL subset and PneumoniaMNIST files were rechecked by SHA-256. CPU comparison experiments ran on the existing data; ECG and pediatric CXR reruns ran sequentially on CUDA. Sepsis, stroke, kidney segmentation and liver segmentation remain blocked. See the [Phase 22 GPU verification](PHASE22_GPU_VERIFICATION.md), [dataset manifest](PHASE22_DATASET_MANIFEST.md), [model results](PHASE22_SEVEN_DISEASE_TRAINING.md) and [final report](PHASE22_FINAL_IMPLEMENTATION_REPORT.md).

## Phase 23 verification addendum

The Windows Python 3.12.10 / PyTorch 2.12.0+cu132 environment again reported CUDA available on the RTX 4050 (driver 621.24, 6,141 MiB). A CUDA tensor sum returned 120, and allocated memory returned to zero after cleanup. D: had 120 GiB free at the sample. No new dataset was downloaded and no model was trained. The five Phase 22 artifacts were checksum-verified and replayed on the recorded source partitions. Public candidates and access/license blockers are documented in the [Phase 23 dataset manifest](PHASE23_DATASET_MANIFEST.md); no permissions or agreements were bypassed.

## Phase 25 downloads and compute

Retrieved a deterministic 2,400-record PhysioNet subset and four CDC public-use NHANES components. The Kaggle stroke collection was not acquired because its upstream reuse rights were unresolved. All fits were CPU-only despite successful CUDA testing in the existing Phase 21 environment. See [sepsis manifest](PHASE25_SEPSIS_DATASET_MANIFEST.md) and [stroke manifest](PHASE25_STROKE_DATASET_MANIFEST.md).

## Phase 29 verification addendum

No datasets were downloaded and no training or held-out evaluation ran in Phase 29. The seven existing registered
artifacts were checksum-verified and replayed on synthetic fixtures in the separate Windows ML environment
(Python 3.12.10, PyTorch 2.12.0+cu132). CUDA was available, but inference ran on CPU through the worker's explicit
CPU loading/tensor path. The default clinical model registry and production inference gates remain unchanged.
Kidney and liver imaging segmentation were not attempted. See the [Phase 29 final report](PHASE29_FINAL_REPORT.md).

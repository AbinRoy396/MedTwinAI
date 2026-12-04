# Phase 29 final report

## Outcome

Phase 29 verified the current backend baseline, completed the configured authenticated synthetic workflow against
disposable PostgreSQL 16, compared default and opt-in OpenAPI contracts, checked grant idempotency, and replayed all
seven pinned offline research artifacts. The work remained within the agreed integration, verification, and handoff
scope.

No frontend source was modified. No dataset was downloaded, no model was trained, no held-out cohort was evaluated,
no clinical gate was enabled, and no commit, push, merge, or deployment was performed. All patient/document content
in Phase 29 integration was synthetic.

## Measured evidence

| Area | Result |
| --- | --- |
| Fresh pre-change full backend baseline | 456 passed, 0 failed, 23 skipped, 2,536 warnings, 213.66 s. |
| Post-change full backend regression | 456 passed, 0 failed, 23 skipped, 2,536 warnings, 191.55 s (3:11), on WSL Python 3.12.10 and disposable PostgreSQL 16.16. |
| Authenticated connected workflow | PASS against the actual configured FastAPI app and disposable PostgreSQL 16.16; in-process `TestClient`, not external-network/uvicorn. |
| Grant repeatability | 12 migrations applied to a second disposable database; explicit grant operation completed three times; all four roles passed and effective permissions were unchanged. |
| Authenticated default OpenAPI | 77 paths / 83 operations; exact hash match with Phase 28; no operation removals/additions or changed common schemas. |
| Document/publication profile | 98 paths / 105 operations; 22 operations added relative to default; no removals or changed common schemas. |
| Research metadata profile | 80 paths / 86 operations; 3 operations added relative to default; no removals or changed common schemas. |
| Research artifact replay | 7/7 checksums and frozen synthetic scores matched. Replay used the CPU-only worker; no held-out evaluation or training occurred. |
| Clinical readiness | All research registry gates remain disabled; no model promotion or production inference activation. |

The default OpenAPI SHA-256 is
`601F34F185A23EB7301D9112D338AC3615F04FC0033EF58076E2716B7711F9B5`. The three snapshot hashes and exact
operation comparison are in the [API contract report](PHASE29_API_CONTRACTS.md).

The first final-suite invocation used the owner URL with its configured `search_path` query and was correctly rejected
by the test fixture's explicit no-query safety guard. The valid rerun used the same loopback disposable database with
a schema-neutral URL, allowing test fixtures to create and drop their own isolated schemas. The reported counts are
from that successful rerun.

After verification, the named PostgreSQL cluster was stopped and only the five explicitly scoped Phase 29 temporary
paths were removed. The external OpenAPI snapshots under `D:\MedTwinAI-phase29\metrics` were retained.

## Artifact replay detail

The Windows ML interpreter was `D:\MedTwinAI-phase21\venv\Scripts\python.exe`, Python 3.12.10, PyTorch
2.12.0+cu132. `torch.cuda.is_available()` returned `True` in the replay process, but the replay did **not** use the
GPU: [research_worker.py](../ai/research_worker.py) loads PyTorch state dictionaries with `map_location="cpu"`,
constructs CPU tensors, and never moves the model to CUDA. All seven calls ran through that CPU-only worker.

| Category/task | Artifact | SHA-256 | Frozen synthetic score |
| --- | --- | --- | ---: |
| CKD benchmark | `phase22_ckd_extra_trees_leaf3.joblib` | `a05e4a646262e61a8c10aa28ca03d9ac6b86f44ceb2966fe5a1614351b67d7f5` | 0.1714787339 |
| Diabetes symptom-survey benchmark | `phase22_diabetes_529_extra_trees_leaf3.joblib` | `53cf4f1582f9e21161267f0aa0d661d51bd324497af04135427f10939c26d87b` | 0.1811343740 |
| Liver benchmark | `phase22_liver_extra_trees_leaf3.joblib` | `a98361b63a409eb85efa7c9be42ec5db66d99c2c2cf67360f054d8b362b7fcbe` | 0.3684003197 |
| ECG abnormal-record benchmark | `phase22_ecg.pt` | `fc6badf8e5720e83c84fe9f4c440e90f87b8e70ede4be4274e375a1a416bb9ef` | 0.4782048464 |
| Pediatric 28×28 CXR benchmark | `phase22_cxr.pt` | `6621f59fcb3c8719ad990bf1d3652e26cb203a78e6897a65f76da658ed82690d` | 0.9749214053 |
| Sepsis hourly-label benchmark | `sepsis_research_v1.joblib` | `f2864d6444255b7196709e445881b2f2a3893e39e4bdb65b0030c20bfacf151f` | 0.3612191265 |
| Cross-sectional prior-stroke status | `stroke_status_research_v1.joblib` | `16c02cb8eabf376e45b0a5e941818dc2cb8ce57273c742ebe30b1125668234cd` | 0.2902394357 |

Scores above are outputs for fixed synthetic fixtures only. They are not test-set metrics, new estimates of model
performance, or predictions for real people. Artifact paths remain external to Git under the registered artifact
roots. Existing held-out metrics and limitations are unchanged.

## Imaging, OCR, and frontend status

- Lung imaging and heart ECG artifacts were replayed only; Phase 29 did not train or evaluate a new image/signal model.
- Kidney and liver imaging experiments were not attempted in Phase 29; no segmentation artifact or clinical task claim was added.
- Local synthetic OCR, correction, and publication were exercised as part of the connected journey. OCR findings were not published without clinician action.
- The default API contract is unchanged. Document, imaging, longitudinal evidence, clinician report, and research catalogue routes remain profile-gated. No frontend code or new public response schema was added.
- See the [connected workflow report](PHASE29_CONNECTED_DEMO.md), [demo runbook](PHASE29_DEMO_RUNBOOK.md),
  [security and acceptance report](PHASE29_SECURITY_AND_ACCEPTANCE.md), and
  [frontend API handoff](FRONTEND_API_HANDOFF.md).

## Remaining constraints

Continue to treat all disease and imaging artifacts as offline research only. Do not claim external/clinical
validation, deploy the optional local profile, or surface model outputs as verified clinical evidence. Production
activation, patient authorization policy, institutional dataset approvals, external validation, and frontend wiring
require separate review and explicit authorization.

# Phase 28 research-model regression

## Artifact integrity and replay

All seven existing offline artifacts remained outside Git. The five Phase 22 artifacts were located under
`D:\MedTwinAI-phase22\artifacts`; the Phase 25 sepsis and cross-sectional stroke-status artifacts were under
`D:\MedTwinAI-phase25\artifacts`. No training job or held-out evaluation was run in Phase 28.

The first attempt to run all replay cases in the isolated WSL test environment produced 8 passes, 2 failures, and
1 skip. The two failures were the ECG and CXR replay cases because that interpreter has no `torch` module. This
environment limitation was not hidden or repaired by installing packages. The existing separate Windows ML
environment reported Python 3.12.10, PyTorch 2.12.0+cu132, and `torch.cuda.is_available() == True`; direct synthetic
replay through the production research worker then loaded all seven artifacts and matched each frozen score within
2e-6 absolute tolerance.

The replay uses CPU inference (`map_location="cpu"`), synthetic inputs, and checksums from the research registry.
The Windows environment's CUDA availability is an environment fact, not evidence that these replay calls used the
GPU. Frozen synthetic scores are software compatibility checks, not clinical predictions or new performance
metrics.

## API safety checks

The research route authorization/disabled-inference tests passed in the backend regression. The opt-in detached
stroke-status HTTP test also passed with its explicitly configured local artifacts; the test verified the
cross-sectional task label and that no prediction row was persisted. Clinical production inference remains
disabled. The sepsis estimator remains research-only; future stroke-risk remains unavailable.

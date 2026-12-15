# v1.6.2 Reproducibility

Commands used from the repository root:

```powershell
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v162_external_disease_eval
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v162_external_cxr_eval
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v162_export_audit
& '.venv\Scripts\python.exe' -m pytest backend/tests -q
push-location frontend; npm.cmd run build; npx.cmd tsc --noEmit; pop-location
push-location frontend; $env:ECG_COMPONENT_SERVER='1'; $env:MEDTWIN_WEB_URL='http://127.0.0.1:3378'; npm.cmd run test:e2e -- --reporter=line; pop-location
```

External classifiers are never fitted or threshold-tuned. The disease evaluation records artifact/source SHA-256, confusion matrices, and class-stratified percentile bootstrap intervals (2,000 replicates, seed 162). The CXR evaluation records checksums for the labels and each image, uses a fixed checkpoint threshold, and bootstraps at patient level. Raw public medical data remain in ignored local storage and were not committed. The historical synthetic generator replay for six disease artifacts reproduces embedded metrics, but it is not held-out predictive validation because original test rows and IDs were not persisted. External evaluation used Python 3.12, scikit-learn 1.7.2, joblib 1.6, NumPy 2.5.4, and the phase19 Torch/Torchvision environment. Backend tests: 624 passed/0 failed/119 skipped; Next.js production build and TypeScript passed; Playwright: 7 passed/0 failed/3 skipped with the local API running in JSON demo mode. PostgreSQL tests were skipped because Docker and a disposable PostgreSQL service are unavailable.

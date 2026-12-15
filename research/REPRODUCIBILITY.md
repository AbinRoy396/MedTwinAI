# Reproducibility

Run from the repository root. Python 3.12 is required by the application code. The older local Python 3.10 venv cannot collect the suite. Use a new venv. This Windows lock was exported from the clean environment used for verification.

```powershell
uv venv --python 3.12 .venv-publication
$p = ".venv-publication/Scripts/python.exe"
uv pip install --python $p -r research/requirements-win-py312.txt
& $p -m pytest backend/tests digital_twin/tests -q
& $p -m scripts.replay_heart_site_benchmark
& $p -m scripts.replay_uci_tabular_benchmarks
& $p -m scripts.replay_pneumonia_benchmark
& $p -m scripts.publication_tabular heart diabetes ckd liver
& $p -m scripts.evaluate_medication_rules_and_simulation --json-output research/results/medication_simulation.json
& $p -m scripts.benchmark_publication_runtime
& $p -m scripts.plot_publication_results
```

The benchmark scripts fetch source datasets from the official endpoints in their loaders and write only aggregate results. The legacy replay checks released artifact bytes before loading. Compare listed file digests with Get-FileHash. Use npm ci from frontend for the locked dependency tree and npm exec -- tsc --noEmit --incremental false for type checking. Historical PostgreSQL and browser instructions are in docs/PHASE29_DEMO_RUNBOOK.md. CPU suffices for all new experiments.

Build in paper with pdflatex, bibtex, then pdflatex twice on medtwin_ieee. Render with pdftoppm. The default IEEEtran conference class is used. Target venue and author metadata are pending.

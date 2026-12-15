# Experiment manifest

- Fixed artifact replay via scripts/replay_heart_site_benchmark.py, scripts/replay_uci_tabular_benchmarks.py, and scripts/replay_pneumonia_benchmark.py.
- Tabular comparison, missingness, and selective evaluation via scripts/publication_tabular.py. Its constants and pipeline constructors are the configuration. Result provenance includes source hashes and software versions.
- Synthetic rules and simulation via scripts/evaluate_medication_rules_and_simulation.py.
- Local load and in-process inference timings via scripts/benchmark_publication_runtime.py.
- The Windows Python 3.10 baseline test attempt failed during collection. System Python 3.12 passed with skips and emitted a NumPy/SHAP compatibility diagnostic in the synthetic rule run. A clean pinned environment was installed to verify the supported stack.

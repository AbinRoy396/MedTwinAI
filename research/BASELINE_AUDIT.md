# Baseline audit

Starting commit be86efcfb46a8e1a4377e991cd9e7617e97ef4f6 on main. Research branch research/publication-upgrade carries pre-existing changes to four tracked training/dependency files and untracked local files. No secrets were read or staged.

Windows host has 16 logical CPUs, 25.5 GB RAM, roughly 81.6 GB free on D:, and an RTX 4050 Laptop GPU with 6141 MiB VRAM. Frontend type check passed with Node 26.13.0 and npm 11.20.0. Existing Windows venv uses Python 3.10 and cannot collect the current backend suite (42 collection errors, including unavailable StrEnum). System Python 3.12.10 has scikit-learn 1.7.2.

Historical reference is docs/evaluation_reports/research_evaluation.md and checked-in model metrics. Historical Phase 29 backend verification used WSL with disposable PostgreSQL. Legacy release registry and isolated research registry have different artifact scopes. Checksum verification is already implemented in ai/model_artifacts.py and ai/research_worker.py.

The two IEEE drafts and Natural Writing checklist were absent from tracked history, workspace and adjacent worktree searches. Review the supplied materials when available.

# Baseline comparisons

The existing local evaluation summary in ai/evaluation/MedTwinAI_Evaluation_Research_Report.md reported active test accuracies of 99.00% CKD, 71.88% diabetes, 80.20% primary heart site, 67.13% liver and 87.34% pneumonia. The new checksum-gated replay reproduced all five rounded values. The same historical summary reported zero positive-class detection for synthetic sepsis, and low macro F1 for the synthetic stroke model. These synthetic results were not independently reproduced here and were excluded from the paper.

Verified clean environment result was 375 passed, 108 skipped and 40 warnings. The initial Python 3.12 environment passed the same tests with 2524 warnings.

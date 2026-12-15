# MedTwinAI v1.3.0 • draft academic release notes

[PR #4](https://github.com/AbinRoy396/MedTwinAI/pull/4) adds a single-lead ECG viewer, quality warnings, candidate peak locations, rate and RR measurements, and patient history to the Digital Twin. Supported inputs include synthetic data, indexed CSV and a constrained WFDB format 16 pair. The revised detector suppresses repeated saturation. Images, PDFs, multichannel imports and interval delineation are unsupported.

The offline MIT-BIH research model missed 34 of 140 eligible positive test windows. No runtime classification, probability, treatment advice or automated forecast changes are provided. Use synthetic data for academic demonstrations. This software has no clinical clearance established by this evaluation.

Back up PostgreSQL first. Apply migration 016 with the migration role, refresh workspace privileges, rebuild with the updated demo requirements and verify authenticated patient access. Existing migrations remain unchanged. The preview can preserve substantial waveform information. Protect backups accordingly. For rollback, revert application deployment and retain the additive table pending review. Test a restore in isolation before replacing data.

[Demo](V13_DEMO_SCRIPT.md) · [Evaluation](V13_ECG_EVALUATION.md) · [Audit](V13_FINAL_RELEASE_AUDIT.md) · [Checklist](V13_FINAL_RELEASE_CHECKLIST.md)

# V2.5 registration

Baseline 57620fa. New external intake limited to first 24 checksum-listed Chapman records, transport only. Physician rhythm annotations are incompatible with five-class negative definitions. No threshold tuning.

Development probes use V2.3 folds and source locks. Compare time-domain plain and residual ECG networks on disjoint subjects, fixed seed 250, five folds, 8 epochs, threshold .5. Compare V2.4 image control to training copies with permuted borders to preserve sensitivity, score clean, permuted and black conditions. Use nested balanced logistic with threshold sweeps for historical stroke and lab ablation on tabular development. Resample paired GRU validation stays for persistence costs. No unblinding, promotion or clinical use.
Research 7d732f2, transfer ff93d76, frontend 065e8e4. See [phase outcomes](V25_FINAL_REPORT.md).

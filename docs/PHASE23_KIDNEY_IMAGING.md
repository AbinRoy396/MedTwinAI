# Phase 23 kidney imaging status

**Status: blocked; no kidney imaging dataset acquired and no segmentation training/evaluation performed.**

No renal CT or ultrasound cohort, patient-grouped split, mask loader, or kidney segmentation checkpoint was present among the verified Phase 22 outputs. Dice, IoU, surface distance and per-case lesion sensitivity are therefore unavailable. The tabular CKD model is not a kidney-image model and does not predict CKD from imaging.

KiTS23 is the closest candidate for a bounded renal CT segmentation task. The official challenge reports 489 training and 110 test cases and distinguishes kidney/tumor/cyst segmentation. Its data terms are CC BY-NC-SA 4.0. Exact download size and a compliant local storage budget were not confirmed against the automatic-acquisition cap, so no download was attempted.

**Next step:** verify the selected KiTS23 release size and permitted use, select an explicitly scoped organ/tumor/cyst target, and pre-register patient-level splits. Start only a compact 2D/2.5D experiment within the available VRAM/time budget; do not make a CKD diagnosis claim.

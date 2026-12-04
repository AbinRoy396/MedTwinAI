# Phase 23 liver imaging status

**Status: blocked; no liver imaging dataset acquired and no segmentation training/evaluation performed.**

No CT/MRI image segmentation artifacts, patient splits, masks, or Dice/IoU results were found in Phase 22 outputs. The existing ILPD tabular classifier is a different task and cannot establish liver or lesion segmentation performance.

The official Medical Segmentation Decathlon Task03 page describes 201 portal-venous CT volumes (131 training, 70 test) with liver/tumor labels and CC BY-SA 4.0. Archive size and patient overlap with LiTS were not verified, so it was not downloaded. LiTS release-specific official terms and overlap are also unresolved; no archive was acquired.

Future work must report liver-organ and lesion metrics separately, split by patient, and evaluate small-lesion sensitivity. **No Dice or IoU result is available.** Do not present segmentation as prediction of every liver disease.

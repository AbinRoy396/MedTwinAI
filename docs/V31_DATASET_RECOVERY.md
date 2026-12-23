# V3.1 dataset recovery

Custodian-only PowerShell after the existing downloader exits. No commands in this section were executed on restricted files. Keep all records, names, log files and credentials on the approved private machine. Never paste the output into an AI session. Check access, available disk and the publisher-supplied manifest separately. Use a dedicated environment with Python 3.11+, NumPy, Pillow, pydicom, scikit-learn and required local codecs. Do not modify the downloader environment.

```powershell
Set-Location -LiteralPath 'D:\New folder\MedTwinAI'
$root = 'D:\MedTwinAI-Restricted\VinDr-PCXR\1.0.0'
$python = 'D:\MedTwinAI-v2\env\Scripts\python.exe'
& $python -m scripts.v31_integrity --offline-after-download $root
```

The checker needs SHA256SUMS.txt, 9,130 entries, 7,728 training and 1,397 test films. A nonzero exit blocks analysis. Missing ancillary files require manual reconciliation against the authorized source. Mismatches must be preserved for investigation. The acquisition utility will not replace a conflicting final file.

Only if images are missing, there is no active transfer, and authorization remains valid, use the existing interactive recovery commands for the affected partition alone. These two commands require network access. Credentials belong only at the local prompt.

```powershell
& $python -m scripts.v24_vindr train
& $python -m scripts.v24_vindr test
& $python -m scripts.v31_integrity --offline-after-download $root
if ($LASTEXITCODE -ne 0) { throw 'Local verification incomplete' }
```

After integrity verification, independently review transform semantics, deduplication, label mapping, subject identifiers, training exclusions and locked scores. The [synthetic bundle contract](../backend/tests/test_v25_transfer.py) and [lock](../ai/evaluation/v24/transfer_lock.json) document required fields. An image ID cannot substitute for a patient ID. No automatic conversion from raw images to adjudicated outcomes exists.

Only with a locally reviewed and authorized reviewed.json, an unused analysis lock and a complete roster, run the following once. The evaluator consumes externally prepared scores. It creates a permanent attempt marker before reading the review file. Preserve failed attempts and keep aggregates private pending review.

```powershell
& $python -m scripts.v25_transfer
```

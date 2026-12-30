# Offline transfer for an authorized custodian

The researcher reports 9,130 verified entries. This session used synthetic fixtures only. [PhysioNet](https://physionet.org/content/vindr-pcxr/1.0.0/) describes pediatric PA imaging in Vietnam, ages under ten, radiologist findings and diseases. The collection section names PTOPH, the background mentions three sites and the de-identification process removes patient identifiers. Neither image IDs nor unmarked findings prove distinct patients or verified negatives. Both model 16 (threshold .73) and 25 (.50) remain blocked. The historical CNN (.34) is a comparator only.

## Sample size check before opening outcomes

The [PediCXR publication](https://pmc.ncbi.nlm.nih.gov/articles/PMC10133237/) reports at most one study per patient and one instance per study. This supports within-release uniqueness. It cannot exclude overlap with the original training populations.

The published distribution lists 89 test images under the specific Pneumonia label. Even if all 89 pass quality checks, that definition falls 50 positives short of the frozen minimum of 139. Keep Evaluate closed for that mapping. The separate bronchopneumonia category cannot simply be added. Do not pool partitions or change the definition to meet the minimum.

Before reserving an attempt, obtain independent confirmation that the intended endpoint, explicit negatives, population and exclusions match the protocol, with at least 139 eligible positive and 350 eligible negative patients. If infeasible, preserve the split and seek a compatible independent cohort. File integrity and the Quality stage alone do not satisfy these requirements.

Unsent request to the custodians

> Can you clarify contributing sites, repeat examinations, split grouping and how verified patient separation can be established without re-identification? How were pneumonia negatives and discordant reads adjudicated, and can a custodian verify exclusion against training cohorts?

## Private procedure

Use an isolated, network-disabled Windows workstation, Python 3.12 with NumPy, Pillow and pydicom 3.0.2, an approved environment and a single custodian-controlled, access-restricted output directory outside the dataset and checkout. Never rotate that directory to repeat an attempt. Preserve all historical attempt markers. No script authenticates the human reviewer or protects against administrator deletion.

```powershell
Set-Location 'D:\New folder\MedTwinAI'
$run = '.\scripts\Invoke-V34VinDrEvaluation.ps1'
$py = 'python.exe'
& $run -Stage SelfTest -Python $py
$out = 'D:\PrivateEvaluation\VinDr-v34'
New-Item -ItemType Directory -Path $out -ErrorAction Stop
Copy-Item 'ai\evaluation\v24\transfer_lock.json' "$out\protocol.json"
$p = @{Python=$py; DatasetRoot='D:\MedTwinAI-Restricted\VinDr-PCXR\1.0.0'; PrivateOutput=$out; ModelIds='16,25,cnn'; Protocol="$out\protocol.json"; EligibilityEvidence="$out\eligibility.json"}
foreach ($stage in 'Preflight','Integrity','Quality') {
    & $run @p -Stage $stage
    if ($LASTEXITCODE) {throw 'Stop for private review'}
}
```

No raw annotation ingestion. Check rejected counts and confirm the PA, orientation, padding, window, signedness and square-image constraints. The frozen transform uses rescaling, .5 and 99.5 percentiles, polarity correction and Lanczos 28×28. Any unsupported conversion needs prospective review. Model owners must supply matching original bytes as artifact-16, artifact-25 and artifact-cnn, validate their exact preprocessing, class order and score generation privately using synthetic inputs. Evaluate loads only these pinned artifacts after reserving the attempt. It computes predictions in CPU batches before opening references. Install compatible CPU PyTorch, scikit-learn, joblib and threadpoolctl in the approved environment.

Prepare eligibility.json according to scripts/v34_fixture.py. Require each GATES flag independently attested, previous_subjects covering every exposed subject, roster of unique authorized subject keys with image SHA-256 only. Never invent linkage. Require a documented exclusion decision for every omitted image before signing. Preserve private keys locally. Proceed only with external approval and an unused confirmation cohort.

```powershell
foreach ($stage in 'Eligibility','Freeze') {
    & $run @p -Stage $stage
    if ($LASTEXITCODE) {throw 'Stop for independent review'}
}
```

Only the independent reviewer may provide reviews.json keyed by frozen image digest with review and reference (pneumonia or verified_absent). Require at least 139 positive and 350 negative distinct patients. Preserve failed attempts. After formal authorization only, run once.

```powershell
& $run @p -Stage Evaluate -OpenReviewedOutcomes
if ($LASTEXITCODE) {throw 'Preserve the attempt for review'}
& $run @p -Stage Aggregate
```

Exit 3 indicates a gate failure, 4 an existing file, 5 invalid or unavailable input. Review aggregates.json privately before any separately approved disclosure. No clinical decision follows.

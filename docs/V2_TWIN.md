# Research twin observation windows

![Synthetic comparison with source history and extrapolation warning](V2_TWIN.png)

New saved comparisons use median_pairwise_slope/1.3. The authenticated patient-scoped transaction takes a server UTC cutoff. Both measured and recorded times must be at or before the cutoff. Legacy naive timestamps use the existing chart UTC convention. Validate time zones at ingestion before relying on this assumption. Excluded-by-time counts are included in total exclusions. Unsupported units, duplicate dates and insufficient usable history remain subject to the existing indicator checks. No missing measurement is synthesized.

The snapshot stores observed span, longest gap in whole days and whether the requested horizon exceeds history. Older runs display an unavailable cutoff. History fingerprints describe eligible inputs. To reproduce, retain method version, configuration and snapshot together. The horizon starts at the last observation, which can precede the cutoff. A historical trajectory cannot be interpreted as a current patient assessment. The visual warning flags extrapolation length only. It cannot measure statistical distribution shift or establish calibration. The shaded ranges are illustrative. Simulations do not model medication effects or estimate causal benefits.

Only saved comparison creation was changed. Direct forecast routes, historical snapshots, model authorization and access controls are unchanged. Historical availability depends on the reliability of the stored chart timestamps. Prospective validation, calibrated uncertainty, full source lineage and general out-of-distribution detection remain open.

## Reproduction

From the repository root in PowerShell run

```powershell
python -m pytest backend/tests/test_twin_simulation.py backend/tests/test_twin_forecast.py backend/tests/test_twin_multidisease.py -q --disable-warnings
Set-Location frontend
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
$env:ECG_COMPONENT_SERVER="1"
$env:MEDTWIN_WEB_URL="http://127.0.0.1:3378"
$env:TWIN_FIXTURE_SCREENSHOT="../docs/V2_TWIN.png"
npx.cmd playwright test e2e/twin.spec.ts
```

Observed 32 passed and one skipped locally because the authenticated PostgreSQL fixture was unavailable. TypeScript and build succeeded. The isolated Chromium test passed using mocked synthetic HTTP responses and checked mobile overflow at 390 pixels. Next emitted a standalone output warning for the local test server. This screenshot demonstrates rendering only.

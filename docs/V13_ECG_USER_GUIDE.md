# Demonstrate ECG analysis

Use the [local setup](V13_ECG_VERIFICATION.md) and a synthetic patient. This academic viewer cannot diagnose disease, rule out dangerous abnormalities or guide medication or treatment. Clinical interpretation requires a qualified professional.

1. Sign in as the assigned reviewer. Confirm the selected patient and open **ECG · Waveform analysis**.
2. Run the 30-second synthetic lead II recording at 250 Hz. Expect about 75 bpm, 800 ms mean RR and 37 markers. Compare the spacing of two peaks with the RR summary. The simulator generates a beat every 0.8 seconds.
3. Zoom, move the time slider and toggle peak markers. Markers indicate algorithm choices. They can be misplaced, especially with noise or inverted complexes. The waveform is a reduced preview.
4. Upload the longer CSV below at 250 Hz, lead II, mV. Check the RR variability fields. They require 60 seconds and 40 intervals. These are descriptive values from detected beats, including any detection errors.
5. Repeat with flat.csv. Expect insufficient quality, a reason and suppressed measurements. Verify that the previous rate disappears. Check original units, lead, sample rate and continuity before retrying.
6. Open history, select an earlier result and compare rates by recording time. Reload and confirm it persists. Switching patients changes the history. Classification stays withheld even for usable recordings. See the [evaluation](V13_ECG_EVALUATION.md).

Generate two local examples in PowerShell after setup.

~~~powershell
@'
from app.ecg_signal import synthetic
from pathlib import Path
x, _ = synthetic(250, 65)
for name, values in [("demo", x), ("flat", x*0)]:
    Path("tmp").mkdir(exist_ok=True)
    with Path("tmp", name+".csv").open("x", encoding="ascii") as f:
        print("sample,value", file=f)
        for i, value in enumerate(values):
            print(f"{i},{value:.6f}", file=f)
'@ | & $python -
~~~

## Import limits

Photographs and PDFs require separately validated digitization and are unsupported. A possible clipping warning means repeated flat peaks or troughs reached the same limit. Inspect the original trace and acquisition settings. An accepted recording can still contain artifacts.

Use a single supported ECG lead, 10–120 seconds at an integer 125–500 Hz. Enter the actual recording time and units (mV or uV). Values must be finite and within ±20 mV after conversion. These are software limits. Performance outside the evaluated 360 Hz recordings is uncertain.

- CSV needs ASCII, the literal header `sample,value` and consecutive sample indices from zero. No timestamps, extra columns or missing rows.
- WFDB needs a matching .hea and .dat pair. Only single-segment, single-channel, signed little-endian format 16 with gain, units, initial value and checksum is supported. See the [header](https://physionet.org/physiotools/wag/header-5.htm) and [signal](https://physionet.org/physiotools/wag/signal-5.htm) specifications. The original multichannel MIT-BIH files belong in the offline research script.

[Desktop capture](ecg-1280.png) · [Mobile capture](ecg-390.png)

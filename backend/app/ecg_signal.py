"""Single-channel research ECG. No clinical delineation or trained model inference."""
import base64
import binascii
from datetime import datetime, timezone
import re
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, find_peaks, sosfiltfilt

VERSION = "qrs-energy-1.3.0-r2"
METHOD = ("Zero-phase 0.5–40 Hz Butterworth filtering, 5–20 Hz derivative energy, "
          "100 ms moving average and local absolute-extremum alignment.")
LIMITS = ("Research only. Peaks are candidate QRS locations. Motion, pacing, ectopy and lead polarity "
          "can shift or hide peaks. No diagnosis, treatment, emergency screening or PR/QRS/QT measurements.")
LEADS = {"I", "II", "III", "aVR", "aVL", "aVF", "MLII", *(f"V{i}" for i in range(1, 7))}
MAX_BYTES = 1_500_000


class Upload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    format: Literal["csv", "wfdb", "synthetic"]
    recorded_at: str = Field(max_length=40)
    sampling_hz: int = Field(ge=125, le=500)
    lead: str = Field(max_length=8)
    unit: Literal["mV", "uV"]
    waveform_b64: str | None = Field(None, min_length=1, max_length=2_000_000)
    header: str | None = Field(None, min_length=1, max_length=4096)

    @model_validator(mode="after")
    def metadata(self):
        t = datetime.fromisoformat(self.recorded_at.replace("Z", "+00:00"))
        try:
            if t.tzinfo is not None:
                t.astimezone(timezone.utc)
        except OverflowError:
            raise ValueError("Recording time outside UTC range") from None
        if t.tzinfo is None or t > datetime.now(timezone.utc) or self.lead not in LEADS:
            raise ValueError("Invalid recording time or lead")
        if (self.format == "wfdb") != (self.header is not None):
            raise ValueError("WFDB requires its matching header")
        if (self.format != "synthetic") != (self.waveform_b64 is not None):
            raise ValueError("Supply a waveform only for CSV or WFDB")
        if self.format == "synthetic" and (self.lead, self.unit) != ("II", "mV"):
            raise ValueError("Demo requires lead II in mV")
        return self


def synthetic(fs: int, seconds: int = 30) -> tuple[np.ndarray, np.ndarray]:
    t = np.arange(fs*seconds)/fs
    beats = np.arange(.5, seconds-.25, .8)
    x = .10*np.sin(2*np.pi*.23*t) + .008*np.sin(2*np.pi*32*t)
    for b in beats:
        for offset, width, amp in [(-.16,.035,.12),(-.035,.012,-.15),(0,.012,1),
                                   (.033,.014,-.22),(.24,.055,.26)]:
            x += amp*np.exp(-.5*((t-b-offset)/width)**2)
    return x, np.rint(beats*fs).astype(int)


def _wfdb(data: bytes, meta: Upload) -> np.ndarray:
    # Parse bytes only. Never treat header fields as paths, URLs or executable directives.
    lines = [s.split() for s in (meta.header or "").splitlines() if s.strip() and not s.startswith("#")]
    if len(lines) != 2 or len(lines[0]) != 4 or len(lines[1]) != 9:
        raise ValueError("Expected single-segment, single-channel WFDB")
    (name, count, rate, length), (file, fmt, gain, bits, zero, initial, checksum, block, lead) = lines
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name) or file != name+".dat":
        raise ValueError("Invalid record name")
    if (count, fmt, bits, block, lead) != ("1", "16", "16", "0", meta.lead):
        raise ValueError("Unsupported channel configuration")
    if float(rate) != meta.sampling_hz or int(length)*2 != len(data):
        raise ValueError("Rate or size mismatch")
    match = re.fullmatch(r"(\d{1,8}(?:\.\d{1,6})?)(?:\((-?\d{1,5})\))?/(mV|uV)", gain)
    if not match or match[3] != meta.unit or float(match[1]) <= 0:
        raise ValueError("Invalid gain or unit")
    baseline = int(match[2] or zero)
    if not all(-32768 <= z <= 32767 for z in (baseline, int(zero))):
        raise ValueError("Invalid ADC offset")
    raw = np.frombuffer(data, dtype="<i2")
    if not raw.size or int(raw[0]) != int(initial) or int(raw.sum()) % 65536 != int(checksum) % 65536:
        raise ValueError("Invalid checksum or initial value")
    if np.any(raw == -32768):
        raise ValueError("Missing WFDB samples")
    return (raw.astype(float)-baseline)/float(match[1])


def decode(meta: Upload) -> np.ndarray:
    fs = meta.sampling_hz
    if meta.format == "synthetic":
        return synthetic(fs)[0]
    try:
        data = base64.b64decode(meta.waveform_b64, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Invalid waveform encoding") from None
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Unsupported size")
    if meta.format == "csv":
        lines = data.decode("ascii").splitlines()
        if lines[0] != "sample,value" or not fs*10 <= len(lines)-1 <= fs*120:
            raise ValueError("Expected sample,value and 10–120 seconds")
        values = []
        for i, row in enumerate(lines[1:]):
            if len(row) > 48 or row.count(",") != 1:
                raise ValueError("Invalid CSV")
            index, value = row.split(",")
            if index != str(i) or not re.fullmatch(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?", value):
                raise ValueError("Missing sample or malformed number")
            values.append(float(value))
        x = np.asarray(values)
    else:
        x = _wfdb(data, meta)
    if meta.unit == "uV":
        x = x/1000
    if not fs*10 <= len(x) <= fs*120 or not np.isfinite(x).all() or np.max(np.abs(x)) > 20:
        raise ValueError("Duration or amplitude outside research limits")
    return x


def analyze(x: np.ndarray, fs: int) -> dict:
    """Heuristic quality gates precede all reported measurements."""
    def reject(reason: str) -> dict:
        return dict(quality="insufficient", reason=reason, peaks=[], measurements=None)

    if not np.isfinite(x).all() or len(x) < 10*fs:
        return reject("Incomplete or nonfinite waveform")
    if np.ptp(x) < .08 or np.max(np.diff(np.r_[0, np.flatnonzero(np.diff(x))+1, len(x)])) >= .5*fs:
        return reject("Flat signal or sustained dropout")
    if np.max(abs(np.diff(x))) > 3:
        return reject("Abrupt discontinuity")
    # Repeated plateaus at the same signal rail suggest amplifier saturation.
    for rail in (x.min(), x.max()):
        edges = np.flatnonzero(np.diff(np.r_[False, x == rail, False]))
        if np.count_nonzero(edges[1::2] - edges[::2] >= np.ceil(.020*fs)) >= 3:
            return reject("Possible clipping at repeated amplitude limits")
    y = sosfiltfilt(butter(3, [.5, 40], btype="bandpass", fs=fs, output="sos"), x)
    band = sosfiltfilt(butter(3, [5, 20], btype="bandpass", fs=fs, output="sos"), y)
    energy = uniform_filter1d(np.diff(band, prepend=band[0])**2, max(1, round(.1*fs)))
    top = np.percentile(energy, 98)
    if top <= 0 or np.median(energy) > .12*top or np.std(band) < .35*np.std(y):
        return reject("Weak QRS contrast or excessive noise")
    candidates = find_peaks(energy, height=.16*top, distance=round(.28*fs))[0]
    w = round(.09*fs)
    peaks = np.array([p-w+np.argmax(np.abs(y[p-w:p+w+1])) for p in candidates
                      if w <= p < len(x)-w], dtype=int)
    rr = np.diff(peaks)/fs
    if (len(peaks) < 6 or peaks[0] > 2*fs or len(x)-peaks[-1] > 2*fs
            or rr.min() < .25 or rr.max() > 2 or np.median(abs(y[peaks])) < .08):
        return reject("Too few reliable peaks or gaps in the detected rhythm")
    ms = rr*1000
    metrics = dict(rate_bpm=round(60/np.mean(rr), 1), rr_ms=np.round(ms, 2).tolist(),
                   mean_rr_ms=round(np.mean(ms), 2), median_rr_ms=round(np.median(ms), 2),
                   sd_rr_ms=None, rmssd_ms=None)
    # Descriptive RR statistics only. Normal-to-normal intervals have not been adjudicated.
    if len(x) >= 60*fs and len(ms) >= 40:
        metrics.update(sd_rr_ms=round(np.std(ms, ddof=1), 2),
                       rmssd_ms=round(np.sqrt(np.mean(np.diff(ms)**2)), 2))
    return dict(quality="usable", reason=None, peaks=peaks.tolist(), measurements=metrics)


def preview(x: np.ndarray, peaks: list[int]) -> list[list]:
    """Bound retained waveform to min/max envelope plus detected samples."""
    indices = set(peaks)
    for block in np.array_split(np.arange(len(x)), min(len(x), 1800)):
        indices.update((int(block[np.argmin(x[block])]), int(block[np.argmax(x[block])])))
    return [[i, round(float(x[i]), 4)] for i in sorted(indices)]

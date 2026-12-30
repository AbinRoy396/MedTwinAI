"""Conservative engineering screens. No diagnostic inference or waveform repair."""

import numpy as np


def quality_issue(signal, fs, expected_leads):
    x = np.asarray(signal, dtype=float)
    if x.ndim != 2 or x.shape[0] != expected_leads or x.shape[1] < 10 * fs:
        return "Missing lead or incomplete recording"
    if not np.isfinite(x).all():
        return "Nonfinite recording"
    if np.any(np.ptp(x, axis=1) < 0.08) or np.max(abs(x)) > 20:
        return "Flat lead or unsupported amplitude"
    for lead in x:
        runs = np.diff(np.r_[0, np.flatnonzero(np.diff(lead)) + 1, len(lead)])
        if runs.max() >= fs * 0.5:
            return "Sustained lead dropout"
        for rail in (lead.min(), lead.max()):
            edges = np.flatnonzero(np.diff(np.r_[False, lead == rail, False]))
            if np.count_nonzero(edges[1::2] - edges[::2] >= np.ceil(0.020 * fs)) >= 3:
                return "Possible clipping at repeated amplitude limits"
    if np.max(abs(np.diff(x, axis=1))) > 3:
        return "Abrupt discontinuity"
    centred = x - x.mean(axis=1, keepdims=True)
    freq = np.fft.rfftfreq(x.shape[1], 1 / fs)
    power = abs(np.fft.rfft(centred, axis=1)) ** 2
    total = power.sum(axis=1)

    def fraction(mask):
        return power[:, mask].sum(axis=1) / total

    if np.any(fraction(freq < 0.5) > 0.65):
        return "Dominant baseline wander"
    # The 100 Hz data cannot resolve mains frequencies at or above Nyquist.
    for hz in (50, 60):
        if fs > 2 * hz and np.any(fraction(abs(freq - hz) <= 1) > 0.15):
            return "Possible power-line interference"
    if np.median(fraction(freq >= 35)) > 0.015:
        return "High-frequency noise"
    seconds = x.shape[1] // fs
    energy = np.std(centred[:, : seconds * fs].reshape(len(x), seconds, fs), axis=2)
    if np.any(energy.max(axis=1) > 6 * np.maximum(0.025, np.median(energy, axis=1))):
        return "Transient amplitude change or possible motion"
    return None

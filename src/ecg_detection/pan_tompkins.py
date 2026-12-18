"""Pan-Tompkins QRS detector.

J. Pan and W. J. Tompkins, "A Real-Time QRS Detection Algorithm",
IEEE Trans. Biomed. Eng. 32(3), 1985.

Pipeline:  band-pass -> derivative -> squaring -> moving-window integration
           -> adaptive thresholds (with search-back and T-wave rejection)
           -> refine each detection to the R-peak.

This is an offline version: it uses zero-phase filtering (filtfilt), so the filters add no delay.
"""

from dataclasses import dataclass

import numpy as np
from scipy.signal import butter, filtfilt, find_peaks


@dataclass
class PanTompkinsResult:
    """Final detections plus the intermediate signals (used for plotting)."""

    r_peaks: np.ndarray  # final detections: sample index of each R-peak
    filtered: np.ndarray  # band-passed ECG
    integrated: np.ndarray  # moving-window integrated signal
    candidate_peaks: np.ndarray  # all peaks of the integrated signal
    qrs_peaks: np.ndarray  # integrated-signal peaks classified as QRS
    threshold: np.ndarray  # threshold used at each candidate peak (for plotting)


def bandpass(x: np.ndarray, fs: float, low: float = 5.0, high: float = 15.0) -> np.ndarray:
    """Butterworth band-pass: keeps the QRS energy, removes baseline wander and muscle noise."""
    b, a = butter(2, [low, high], btype="band", fs=fs)
    return filtfilt(b, a, x)


def derivative(x: np.ndarray, fs: float) -> np.ndarray:
    """Five-point derivative from the original paper: highlights the steep QRS slopes."""
    h = np.array([1, 2, 0, -2, -1]) * (fs / 8.0)
    return np.convolve(x, h, mode="same")


def moving_window_integration(x: np.ndarray, fs: float, window_s: float = 0.150) -> np.ndarray:
    """Average over a window about as wide as a QRS complex (150 ms)."""
    n = max(1, round(window_s * fs))
    return np.convolve(x, np.ones(n) / n, mode="same")


def detect_qrs(ecg: np.ndarray, fs: float) -> PanTompkinsResult:
    """Detect heartbeats in a single-lead ECG. Returns R-peak sample indices and intermediate signals."""
    # 1-4: filter, differentiate, square, smooth -> QRS shows up as a bump
    filtered = bandpass(ecg, fs)
    integrated = moving_window_integration(derivative(filtered, fs) ** 2, fs)

    refractory = int(0.200 * fs)  # no two beats within 200 ms (physiologically impossible)
    t_wave_window = int(0.360 * fs)  # peaks this soon after a beat might be T-waves
    # every local max of the integrated signal is a possible beat
    candidates, _ = find_peaks(integrated, distance=refractory)

    # --- initialise signal/noise levels from the first 2 seconds ---
    init = integrated[: int(2 * fs)]
    spki = 0.25 * init.max()  # running estimate of QRS peak height
    npki = 0.5 * init.mean()  # running estimate of noise peak height

    qrs: list[int] = []  # accepted beats (integrated-signal positions)
    rr_recent: list[int] = []  # recent beat-to-beat intervals
    thresholds = np.zeros(len(candidates))
    # slope of the filtered ECG, used to tell QRS (steep) from T-wave (gentle)
    slope = np.abs(np.gradient(filtered))
    slope_win = int(0.075 * fs)

    def max_slope(i: int) -> float:
        """Steepest slope in the 75 ms leading up to sample i."""
        return slope[max(0, i - slope_win) : i + 1].max()

    # go through candidates in time order, deciding beat vs noise
    for k, peak in enumerate(candidates):
        th1 = npki + 0.25 * (spki - npki)
        thresholds[k] = th1
        value = integrated[peak]

        # --- search-back: if we've gone too long without a beat, we probably missed one ---
        if qrs and rr_recent:
            rr_avg = np.mean(rr_recent[-8:])
            if peak - qrs[-1] > 1.66 * rr_avg:
                between = candidates[(candidates > qrs[-1] + refractory) & (candidates < peak)]
                if len(between):
                    best = between[np.argmax(integrated[between])]
                    if integrated[best] > 0.5 * th1:  # lower threshold for missed beats
                        rr_recent.append(best - qrs[-1])
                        qrs.append(int(best))
                        spki = 0.25 * integrated[best] + 0.75 * spki

        # above threshold -> beat (unless it's a T-wave); below -> noise
        if value > th1:
            # --- T-wave rejection: a peak soon after a beat with a gentle slope is a T-wave ---
            if qrs and peak - qrs[-1] < t_wave_window and max_slope(peak) < 0.5 * max_slope(qrs[-1]):
                npki = 0.125 * value + 0.875 * npki
                continue
            if qrs:
                rr_recent.append(peak - qrs[-1])
            qrs.append(int(peak))
            spki = 0.125 * value + 0.875 * spki
        else:
            npki = 0.125 * value + 0.875 * npki

    # remove any duplicates added by search-back
    qrs_peaks = np.array(sorted(set(qrs)), dtype=int)

    # --- refine: the R-peak is the largest deflection of the filtered ECG near each detection ---
    half = int(0.100 * fs)
    r_peaks = []
    for p in qrs_peaks:
        lo, hi = max(0, p - half), min(len(filtered), p + half)
        r_peaks.append(lo + int(np.argmax(np.abs(filtered[lo:hi]))))
    r_peaks = np.unique(np.array(r_peaks, dtype=int))

    return PanTompkinsResult(
        r_peaks=r_peaks,
        filtered=filtered,
        integrated=integrated,
        candidate_peaks=candidates,
        qrs_peaks=qrs_peaks,
        threshold=thresholds,
    )

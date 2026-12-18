"""Tests on a synthetic ECG, so they run without downloading any data."""

import numpy as np

from ecg_detection import detect_qrs, match_beats

FS = 360.0


def synthetic_ecg(heart_rate_bpm: float = 72, seconds: float = 30, seed: int = 0):
    """Gaussian-shaped QRS spikes plus T-waves, baseline wander and noise."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * FS)) / FS
    rr = 60 / heart_rate_bpm
    regular = np.arange(0.5, seconds - 0.5, rr)
    beat_times = regular + rng.normal(0, 0.02, len(regular))  # slight heart-rate variability
    x = np.zeros_like(t)
    for bt in beat_times:
        x += 1.0 * np.exp(-0.5 * ((t - bt) / 0.010) ** 2)  # sharp QRS
        x += 0.3 * np.exp(-0.5 * ((t - bt - 0.25) / 0.040) ** 2)  # broad T-wave
    x += 0.3 * np.sin(2 * np.pi * 0.3 * t)  # baseline wander (breathing)
    x += 0.03 * rng.standard_normal(len(t))  # noise
    return x, np.round(beat_times * FS).astype(int)


def test_detects_all_synthetic_beats():
    """At a normal heart rate, nearly every beat should be found with no false alarms."""
    x, truth = synthetic_ecg()
    score = match_beats(truth, detect_qrs(x, FS).r_peaks, FS)
    assert score.sensitivity > 0.99
    assert score.ppv > 0.99


def test_works_at_high_heart_rate():
    """Beats are close together at 150 bpm; make sure none get skipped."""
    x, truth = synthetic_ecg(heart_rate_bpm=150)
    score = match_beats(truth, detect_qrs(x, FS).r_peaks, FS)
    assert score.sensitivity > 0.98


def test_match_beats_counts():
    """TP / FP / FN counting on a tiny hand-made example."""
    ref = np.array([100, 500, 900])
    det = np.array([102, 498, 700])  # two hits, one false detection, one miss (900)
    s = match_beats(ref, det, FS)
    assert (s.tp, s.fp, s.fn) == (2, 1, 1)


def test_each_reference_beat_matched_once():
    """A reference beat can't be claimed by two detections."""
    ref = np.array([1000])
    det = np.array([995, 1005])  # two detections for one beat -> one TP, one FP
    s = match_beats(ref, det, FS)
    assert (s.tp, s.fp) == (1, 1)

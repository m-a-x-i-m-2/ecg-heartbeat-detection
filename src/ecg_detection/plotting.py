"""Figures for the README."""

import matplotlib.pyplot as plt
import numpy as np

from ecg_detection.data import Record
from ecg_detection.evaluate import Score
from ecg_detection.pan_tompkins import PanTompkinsResult

plt.rcParams.update({"font.size": 11, "savefig.dpi": 200, "axes.spines.top": False,
                     "axes.spines.right": False})  # fmt: skip

GREEN, RED, ORANGE, BLUE = "#1a9850", "#d73027", "#f46d43", "#2166ac"


def _in(idx: np.ndarray, lo: int, hi: int) -> np.ndarray:
    """Keep only the indices that fall inside [lo, hi)."""
    return idx[(idx >= lo) & (idx < hi)]


def pipeline_figure(rec: Record, res: PanTompkinsResult, score: Score,
                    start_s: float = 0.0, length_s: float = 10.0):  # fmt: skip
    """Three panels: raw ECG with reference beats, integrated signal + threshold, detections."""
    # convert the time window to sample indices
    lo = int(start_s * rec.fs)
    hi = min(len(rec.signal), lo + int(length_s * rec.fs))
    t = np.arange(lo, hi) / rec.fs

    fig, axes = plt.subplots(3, 1, figsize=(11, 7.5), sharex=True)

    # panel 1: raw signal with the cardiologist's beats
    ax = axes[0]
    ax.plot(t, rec.signal[lo:hi], color="0.2", lw=0.9)
    ref = _in(rec.beats, lo, hi)
    ax.plot(ref / rec.fs, rec.signal[ref], "v", color=BLUE, ms=7, label="Cardiologist annotation")
    ax.set_ylabel("ECG (mV)")
    ax.set_title(f"MIT-BIH record {rec.name}: raw signal", loc="left", fontsize=11)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), frameon=False, ncol=3, fontsize=9.5)

    # panel 2: integrated signal and the threshold it is compared with
    ax = axes[1]
    ax.plot(t, res.integrated[lo:hi], color="0.2", lw=0.9, label="Integrated signal")
    cand = res.candidate_peaks
    mask = (cand >= lo) & (cand < hi)
    ax.step(cand[mask] / rec.fs, res.threshold[mask], where="post", color=ORANGE, lw=1.2,
            label="Adaptive threshold")  # fmt: skip
    ax.set_ylabel("Energy (a.u.)")
    ax.set_title("After band-pass → derivative → squaring → integration", loc="left", fontsize=11)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), frameon=False, ncol=3, fontsize=9.5)

    # panel 3: filtered signal, with each detection coloured by outcome
    ax = axes[2]
    ax.plot(t, res.filtered[lo:hi], color="0.2", lw=0.9)
    for idx, marker, color, label in [
        (_in(score.tp_idx, lo, hi), "o", GREEN, "Correct detection"),
        (_in(score.fp_idx, lo, hi), "x", RED, "False detection"),
        (_in(score.fn_idx, lo, hi), "s", RED, "Missed beat"),
    ]:
        if len(idx):
            ax.plot(idx / rec.fs, res.filtered[idx], marker, color=color, ms=7, mew=2,
                    mfc="none" if marker == "s" else color, label=label)  # fmt: skip
    ax.set_ylabel("Filtered (mV)")
    ax.set_xlabel("Time (s)")
    ax.set_title("Detections", loc="left", fontsize=11)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), frameon=False, ncol=3, fontsize=9.5)

    fig.tight_layout()
    return fig


def per_record_figure(names: list[str], se: np.ndarray, ppv: np.ndarray):
    """Sensitivity and positive predictivity for every record."""
    fig, ax = plt.subplots(figsize=(12, 4))
    x = np.arange(len(names))  # one pair of bars per record
    ax.bar(x - 0.2, 100 * se, 0.4, color=BLUE,
           label=r"Sensitivity:  $\mathrm{Se} = \frac{TP}{TP + FN}$")
    ax.bar(x + 0.2, 100 * ppv, 0.4, color=ORANGE,
           label=r"Positive predictivity:  $+P = \frac{TP}{TP + FP}$")
    ax.set_xticks(x, names, rotation=90, fontsize=8)
    ax.set_ylabel("%")
    ax.set_ylim(min(80, 100 * min(se.min(), ppv.min()) - 2), 100.5)
    ax.axhline(99, color="0.5", ls="--", lw=0.8)
    ax.set_xlabel("MIT-BIH record")
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), frameon=False, ncol=2)
    fig.tight_layout()
    return fig

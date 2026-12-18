"""Plot any stretch of any record, to look at where the detector fails.

Examples:
    uv run python scripts/plot_record.py 108            # first 10 s of record 108
    uv run python scripts/plot_record.py 108 300        # from 300 s
    uv run python scripts/plot_record.py 108 errors     # jump to the first error
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ecg_detection import detect_qrs, match_beats
from ecg_detection.data import load_record
from ecg_detection.plotting import pipeline_figure

FIG_DIR = Path(__file__).resolve().parents[1] / "figures"


def main() -> None:
    """Run the detector on one record and save/show a 3-panel figure."""
    # command-line args: record name, then start time in seconds (or "errors")
    name = sys.argv[1] if len(sys.argv) > 1 else "100"
    where = sys.argv[2] if len(sys.argv) > 2 else "0"

    # load the data, detect beats, score against the annotations
    rec = load_record(name)
    res = detect_qrs(rec.signal, rec.fs)
    s = match_beats(rec.beats, res.r_peaks, rec.fs)

    # work out where in the record to start plotting
    if where == "errors":
        # all false positives and false negatives, in time order
        errors = np.sort(np.concatenate([s.fp_idx, s.fn_idx]))
        start = max(0.0, errors[0] / rec.fs - 5) if len(errors) else 0.0
        print(f"{len(errors)} errors in record {name}; showing the first one")
    else:
        start = float(where)

    # draw 10 s from `start`, save as png, and open a window
    fig = pipeline_figure(rec, res, s, start_s=start, length_s=10)
    out = FIG_DIR / f"record_{name}_{int(start)}s.png"
    fig.savefig(out)
    print(f"Saved {out}")
    plt.show()


if __name__ == "__main__":
    main()

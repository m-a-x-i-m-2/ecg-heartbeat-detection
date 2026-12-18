"""Evaluate Pan-Tompkins on all 48 MIT-BIH records and make every README figure.

Run with:   uv run python scripts/run_all.py
First run downloads about 100 MB from PhysioNet into data/ (only once).
"""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ecg_detection import detect_qrs, match_beats
from ecg_detection.data import MITDB_RECORDS, download, load_record
from ecg_detection.plotting import per_record_figure, pipeline_figure

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR, RES_DIR = ROOT / "figures", ROOT / "results"
FIG_DIR.mkdir(exist_ok=True)
RES_DIR.mkdir(exist_ok=True)


def main() -> None:
    """Score every record, print a summary, and write tables + figures."""
    download(MITDB_RECORDS)
    rows = []  # one dict of results per record
    # run the detector on each record and score it
    for name in MITDB_RECORDS:
        rec = load_record(name)
        res = detect_qrs(rec.signal, rec.fs)
        s = match_beats(rec.beats, res.r_peaks, rec.fs)
        rows.append({"record": name, "beats": len(rec.beats), "tp": s.tp, "fp": s.fp,
                     "fn": s.fn, "se": s.sensitivity, "ppv": s.ppv})  # fmt: skip
        print(f"{name}: beats={len(rec.beats):5d}  FP={s.fp:4d}  FN={s.fn:4d}  "
              f"Se={100 * s.sensitivity:6.2f}%  +P={100 * s.ppv:6.2f}%")  # fmt: skip
        # record 100 is the clean example used as the README hero figure
        if name == "100":
            pipeline_figure(rec, res, s, start_s=0, length_s=10).savefig(FIG_DIR / "hero_pipeline.png")
            plt.close("all")

    # overall totals across all records
    tp, fp, fn = (sum(r[k] for r in rows) for k in ("tp", "fp", "fn"))
    total_se, total_ppv = tp / (tp + fn), tp / (tp + fp)
    print(f"\nTOTAL: beats={tp + fn}  FP={fp}  FN={fn}  "
          f"Se={100 * total_se:.2f}%  +P={100 * total_ppv:.2f}%")  # fmt: skip

    # results table (CSV for analysis, Markdown to paste into the README)
    with open(RES_DIR / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    with open(RES_DIR / "results.md", "w") as f:
        f.write("| Record | Beats | FP | FN | Se (%) | +P (%) |\n|---|---|---|---|---|---|\n")
        f.writelines(f"| {r['record']} | {r['beats']} | {r['fp']} | {r['fn']} | "
                    f"{100 * r['se']:.2f} | {100 * r['ppv']:.2f} |\n" for r in rows)  # fmt: skip
        f.write(f"| **Total** | **{tp + fn}** | **{fp}** | **{fn}** | "
                f"**{100 * total_se:.2f}** | **{100 * total_ppv:.2f}** |\n")  # fmt: skip

    # bar chart of Se and +P per record
    names = [r["record"] for r in rows]
    se = np.array([r["se"] for r in rows])
    ppv = np.array([r["ppv"] for r in rows])
    per_record_figure(names, se, ppv).savefig(FIG_DIR / "per_record.png")

    # point the user at the records with the most mistakes
    worst = sorted(rows, key=lambda r: r["fp"] + r["fn"], reverse=True)[:3]
    print("Worst records (most errors):", ", ".join(r["record"] for r in worst))
    print("Look at them with:  uv run python scripts/plot_record.py <record> <start_seconds>")
    print(f"Saved figures to {FIG_DIR} and tables to {RES_DIR}")


if __name__ == "__main__":
    main()

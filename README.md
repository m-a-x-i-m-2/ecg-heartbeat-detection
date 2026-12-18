# ECG Heartbeat Detection with Pan–Tompkins

![tests](https://github.com/m-a-x-i-m-2/ecg-heartbeat-detection/actions/workflows/tests.yml/badge.svg)

> **Detects heartbeats in all 48 MIT-BIH Arrhythmia recordings with XX.XX % sensitivity and XX.XX % positive predictivity**, using a from-scratch Python implementation of the Pan–Tompkins algorithm.
>
> *(Replace the XX values with the TOTAL line printed by `scripts/run_all.py`.)*

![Pan-Tompkins pipeline on MIT-BIH record 100](figures/hero_pipeline.png)

## Results

Evaluated on all 48 half-hour records of the [MIT-BIH Arrhythmia Database](https://physionet.org/content/mitdb/1.0.0/) (about 110,000 annotated beats), against cardiologist annotations with a ±150 ms matching tolerance.

| Metric | Value |
|---|---|
| Annotated beats | XXXXX |
| Missed beats (FN) | XXX |
| False detections (FP) | XXX |
| **Sensitivity** TP / (TP + FN) | **XX.XX %** |
| **Positive predictivity** TP / (TP + FP) | **XX.XX %** |

![Per-record results](figures/per_record.png)

Full per-record table: [results/results.md](results/results.md)

## Where it fails, and why

*(Write this after looking at your 3 worst records with `scripts/plot_record.py <record> errors`. Typical causes: heavy noise and electrode motion in record 105, very large T-waves or wide abnormal beats in records 108 and 203, sudden amplitude changes. Explain what the algorithm "sees" in those cases. This section is what shows real understanding.)*

## How it works

The QRS complex (the sharp spike of each heartbeat) is the steepest, highest-energy part of the ECG. Pan–Tompkins turns that into a simple signal to threshold:

1. **Band-pass filter (5–15 Hz):** keeps the QRS frequency band, removes baseline wander (breathing, < 1 Hz) and muscle noise / power-line interference.
2. **Derivative:** emphasises steep slopes, which QRS complexes have and P- and T-waves don't.
3. **Squaring:** makes everything positive and amplifies large slopes non-linearly.
4. **Moving-window integration (150 ms):** merges each QRS into one smooth energy bump.
5. **Adaptive thresholding:** running estimates of the signal peak level SPK and noise peak level NPK, updated as
   `SPK ← 0.125·peak + 0.875·SPK`, with threshold `NPK + 0.25·(SPK − NPK)`. This adapts to amplitude changes across patients and over time.
6. **Search-back:** if no beat is found within 166 % of the average RR interval, look back with half the threshold (a beat was probably missed).
7. **T-wave rejection:** a peak within 360 ms of the previous beat whose maximal slope is less than half of that beat's slope is classified as a T-wave.
8. **R-peak refinement:** the final location is the largest deflection of the filtered ECG near each detection.

This implementation is offline (zero-phase `filtfilt` filtering); the original algorithm runs in real time with causal filters.

## Run it

```bash
uv sync                                       # install dependencies
uv run python scripts/run_all.py              # download data (~100 MB, once), evaluate, make figures
uv run python scripts/plot_record.py 108 errors   # inspect failures of one record
uv run pytest                                 # run tests (synthetic ECG, no download needed)
```

## Project structure

```
src/ecg_detection/
  pan_tompkins.py   the detector
  evaluate.py       matching detections to annotations, Se and +P
  data.py           downloading and loading MIT-BIH records
  plotting.py       figures
scripts/            reproduce all results and figures
tests/              unit tests on synthetic ECG
results/            per-record results table
```

## References

1. J. Pan and W. J. Tompkins, "A Real-Time QRS Detection Algorithm," *IEEE Transactions on Biomedical Engineering*, 32(3), 1985.
2. G. B. Moody and R. G. Mark, "The impact of the MIT-BIH Arrhythmia Database," *IEEE Engineering in Medicine and Biology*, 20(3), 2001.
3. A. L. Goldberger et al., "PhysioBank, PhysioToolkit, and PhysioNet," *Circulation*, 101(23), 2000.

# ECG Heartbeat Detection with Pan–Tompkins

![tests](https://github.com/m-a-x-i-m-2/ecg-heartbeat-detection/actions/workflows/tests.yml/badge.svg)

> **Detects heartbeats in all 48 MIT-BIH Arrhythmia recordings with 99.56 % sensitivity and 99.12 % positive predictivity**, using a Python implementation of the Pan–Tompkins algorithm.
>
>

![Pan-Tompkins pipeline on MIT-BIH record 100](figures/hero_pipeline.png)

## Results

Evaluated on all 48 half-hour records of the [MIT-BIH Arrhythmia Database](https://physionet.org/content/mitdb/1.0.0/) (about 110,000 annotated beats), against cardiologist annotations with a ±150 ms matching tolerance.


The database's 48 records are not numbered 1–48: records 100–124 were chosen at random from routine hospital recordings, and records 200–234 were selected because they contain rare or difficult arrhythmias (gaps in the numbering are part of the original database). 

| Metric | Value |
|---|---|
| Annotated beats | 109494 |
| Missed beats (FN) | 478 |
| False detections (FP) | 973 |
| **Sensitivity** TP / (TP + FN) | **99.56 %** |
| **Positive predictivity** TP / (TP + FP) | **99.12 %** |

![Per-record results](figures/per_record.png)

Full per-record table: [results/results.md](results/results.md)
The chart shows sensitivity (blue) and positive predictivity (orange) for each record; the dashed line marks 99%.

## Where it fails, and why
The detector is nearly perfect on most records: 12 of the 48 have no errors at all. Most errors come from a few difficult records: three records (207, 108, 114) cause 859 of the 973 false detections, and three (114, 203, 201) cause 282 of the 478 missed beats.

| Record | Errors | What goes wrong |
|---|---|---|
| 207 | 387 false detections | Stretches of fast, abnormal waves with no beat annotations (the record contains ventricular flutter). The detector fires on these waves. |
| 108 | 305 false detections | Each beat is counted twice: a small energy bump just before each QRS crosses the threshold. |
| 114 | 167 false, 153 missed | The wrong ECG lead is analysed (this record stores its leads in reverse order), and in that lead the QRS is small. |
| 203 | 77 missed, 19 false | Heavy noise, and beats that vary strongly in size and shape. |
| 201 | 52 missed | Irregular rhythm and beats of varying shape. |

### Record 207: no beats annotated, but the detector fires
![Record 207](figures/record_207_33s.png)

Up to about 40 s the detector works. After that the ECG turns into fast, regular waves that the cardiologists did not annotate as individual beats. To the detector these waves look like QRS complexes: they are steep, and their energy bumps clear the threshold, so every one is counted (red crosses).

### Record 108: every beat counted twice
![Record 108](figures/record_108_0s.png)

In the middle panel, each large energy hill has a small shoulder about 0.2 s before it. The threshold in this record is low (about 10), and the shoulders (about 15) cross it. They are also more than 200 ms before the real beat, so the refractory period does not filter them out. Each beat is detected twice, once at the shoulder and once at the QRS. The T-wave check only looks *after* a beat, so it cannot catch a bump that comes *before* one.

### Record 114: a small QRS in the wrong lead
![Record 114](figures/record_114_0s.png)

In this record the two leads are stored in the opposite order, so channel 0 is lead V5 instead of MLII. In this lead the QRS energy peaks are only about 10, compared with 60–1000 in the other records. Small bumps after each beat come close to the threshold and sometimes cross it (red crosses).

### Record 203: noise and very different beat sizes
![Record 203](figures/record_203_5s.png)

The first seconds are very noisy, and the beats vary widely: energy peaks range from about 200 to 1000. The large beats push the adaptive threshold up, so a small, differently shaped beat at about 10.7 s stays below it and is missed (red square).

### Possible improvements
- Select the MLII lead by name instead of position (fixes record 114).
- Add a check for bumps shortly *before* a beat, similar to the T-wave check (record 108).
- Detect and skip stretches of flutter or heavy noise instead of forcing beat decisions there (records 207 and 203).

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

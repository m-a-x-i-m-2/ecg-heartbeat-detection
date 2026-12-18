"""Score detections against reference annotations."""

from dataclasses import dataclass

import numpy as np


@dataclass
class Score:
    """Counts and sample indices from comparing detections to reference beats."""

    tp: int  # true positives: detected beats that match a real beat
    fp: int  # false positives: detections with no real beat nearby
    fn: int  # false negatives: real beats that were missed
    tp_idx: np.ndarray  # matched detections
    fp_idx: np.ndarray  # false detections
    fn_idx: np.ndarray  # missed reference beats

    @property
    def sensitivity(self) -> float:
        """Se = TP / (TP + FN): fraction of real beats found."""
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else float("nan")

    @property
    def ppv(self) -> float:
        """+P = TP / (TP + FP): fraction of detections that are real beats."""
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else float("nan")


def match_beats(reference: np.ndarray, detected: np.ndarray, fs: float, tol_s: float = 0.150) -> Score:
    """Match each detection to the nearest unused reference beat within +/- tol_s seconds."""
    reference = np.sort(np.asarray(reference))  # sorted so searchsorted works
    detected = np.sort(np.asarray(detected))
    tol = tol_s * fs  # tolerance in samples
    used = np.zeros(len(reference), dtype=bool)  # reference beats already matched
    tp_idx, fp_idx = [], []

    for d in detected:
        # the two closest reference beats are the ones either side of d
        j = np.searchsorted(reference, d)
        best, best_dist = -1, np.inf
        for c in (j - 1, j):
            if 0 <= c < len(reference) and not used[c]:
                dist = abs(reference[c] - d)
                if dist <= tol and dist < best_dist:
                    best, best_dist = c, dist
        # matched -> true positive, otherwise a false positive
        if best >= 0:
            used[best] = True
            tp_idx.append(d)
        else:
            fp_idx.append(d)

    fn_idx = reference[~used]  # reference beats nobody matched = misses
    return Score(
        tp=len(tp_idx),
        fp=len(fp_idx),
        fn=len(fn_idx),
        tp_idx=np.array(tp_idx, dtype=int),
        fp_idx=np.array(fp_idx, dtype=int),
        fn_idx=fn_idx.astype(int),
    )

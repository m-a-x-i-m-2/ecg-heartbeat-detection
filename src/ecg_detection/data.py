"""Loading MIT-BIH Arrhythmia Database records (downloaded once from PhysioNet into data/)."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import wfdb

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

# The 48 records of the MIT-BIH Arrhythmia Database
MITDB_RECORDS = [
    "100", "101", "102", "103", "104", "105", "106", "107", "108", "109",
    "111", "112", "113", "114", "115", "116", "117", "118", "119", "121",
    "122", "123", "124", "200", "201", "202", "203", "205", "207", "208",
    "209", "210", "212", "213", "214", "215", "217", "219", "220", "221",
    "222", "223", "228", "230", "231", "232", "233", "234",
]  # fmt: skip

# Annotation symbols that mark an actual heartbeat (others mark rhythm changes, noise, etc.)
BEAT_SYMBOLS = set("NLRBAaJSVrFejnE/fQ?")


@dataclass
class Record:
    """One ECG recording plus its reference (cardiologist) beat annotations."""

    name: str
    signal: np.ndarray  # first channel (usually lead MLII), in mV
    fs: float  # sampling frequency in Hz (360 for MIT-BIH)
    beats: np.ndarray  # sample indices of annotated heartbeats
    beat_symbols: np.ndarray  # beat type of each annotated beat


def download(records: list[str] | None = None, data_dir: Path = DATA_DIR) -> None:
    """Download records from PhysioNet (skips files that are already there)."""
    records = records or MITDB_RECORDS
    missing = [r for r in records if not (data_dir / f"{r}.dat").exists()]
    if missing:
        data_dir.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {len(missing)} record(s) from PhysioNet into {data_dir} ...")
        wfdb.dl_database("mitdb", str(data_dir), records=missing)


def load_record(name: str, data_dir: Path = DATA_DIR) -> Record:
    """Load one record and its beat annotations, downloading it if needed."""
    download([name], data_dir)  # no-op if the files are already there
    path = str(data_dir / name)
    rec = wfdb.rdrecord(path)
    ann = wfdb.rdann(path, "atr")
    # keep only annotations that are real heartbeats
    symbols = np.array(ann.symbol)
    is_beat = np.isin(symbols, list(BEAT_SYMBOLS))
    return Record(
        name=name,
        signal=rec.p_signal[:, 0],
        fs=float(rec.fs),
        beats=np.asarray(ann.sample)[is_beat],
        beat_symbols=symbols[is_beat],
    )

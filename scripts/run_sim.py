"""Reproduce every figure in the README. Run with:  uv run python scripts/run_sim.py"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from project_name.channel import ber_bpsk_theory, simulate_uncoded_ber

FIG_DIR = Path(__file__).resolve().parents[1] / "figures"
FIG_DIR.mkdir(exist_ok=True)

plt.rcParams.update({"font.size": 12, "figure.dpi": 100, "savefig.dpi": 200})


def main() -> None:
    rng = np.random.default_rng(0)  # fixed seed -> reproducible results
    ebn0_db = np.arange(0, 9)
    sim = [simulate_uncoded_ber(e, rng) for e in ebn0_db]

    fine = np.linspace(0, 9, 200)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.semilogy(fine, ber_bpsk_theory(fine), "-", label="Uncoded BPSK (theory)")
    ax.semilogy(ebn0_db, sim, "o", label="Uncoded BPSK (simulation)")
    ax.set_xlabel(r"$E_b/N_0$ (dB)")
    ax.set_ylabel("Bit error rate")
    ax.set_ylim(1e-6, 1)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    out = FIG_DIR / "ber_hero.png"
    fig.savefig(out)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()

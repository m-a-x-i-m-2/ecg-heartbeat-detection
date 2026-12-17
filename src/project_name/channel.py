"""BPSK over an AWGN channel: the building block for every coding project."""

import numpy as np
from scipy.special import erfc


def bpsk_modulate(bits: np.ndarray) -> np.ndarray:
    """Map bits 0 -> +1 and 1 -> -1."""
    return 1.0 - 2.0 * bits


def noise_sigma(ebn0_db: float, rate: float = 1.0) -> float:
    """Noise standard deviation for unit-energy BPSK at a given Eb/N0 (dB) and code rate."""
    ebn0 = 10 ** (ebn0_db / 10)
    return np.sqrt(1.0 / (2.0 * rate * ebn0))


def awgn(x: np.ndarray, sigma: float, rng: np.random.Generator) -> np.ndarray:
    """Add white Gaussian noise with standard deviation sigma."""
    return x + sigma * rng.standard_normal(x.shape)


def hard_decision(y: np.ndarray) -> np.ndarray:
    """Negative received value -> bit 1, otherwise bit 0."""
    return (y < 0).astype(np.int8)


def ber_bpsk_theory(ebn0_db: np.ndarray) -> np.ndarray:
    """Theoretical uncoded BPSK bit error rate: 0.5 * erfc(sqrt(Eb/N0))."""
    ebn0 = 10 ** (np.asarray(ebn0_db) / 10)
    return 0.5 * erfc(np.sqrt(ebn0))


def simulate_uncoded_ber(
    ebn0_db: float,
    rng: np.random.Generator,
    min_errors: int = 100,
    batch: int = 100_000,
    max_bits: int = 10_000_000,
) -> float:
    """Monte-Carlo BER: keep simulating until min_errors errors are seen (or max_bits is reached)."""
    sigma = noise_sigma(ebn0_db)
    errors, total = 0, 0
    while errors < min_errors and total < max_bits:
        bits = rng.integers(0, 2, batch, dtype=np.int8)
        y = awgn(bpsk_modulate(bits), sigma, rng)
        errors += int(np.count_nonzero(hard_decision(y) != bits))
        total += batch
    return errors / total

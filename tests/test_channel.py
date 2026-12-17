import numpy as np

from project_name.channel import (
    ber_bpsk_theory,
    bpsk_modulate,
    hard_decision,
    simulate_uncoded_ber,
)


def test_noiseless_roundtrip():
    rng = np.random.default_rng(0)
    bits = rng.integers(0, 2, 1000, dtype=np.int8)
    assert np.array_equal(hard_decision(bpsk_modulate(bits)), bits)


def test_simulation_matches_theory():
    rng = np.random.default_rng(0)
    for ebn0_db in [0.0, 2.0, 4.0]:
        sim = simulate_uncoded_ber(ebn0_db, rng, min_errors=2000)
        theory = ber_bpsk_theory(ebn0_db)
        assert abs(sim - theory) / theory < 0.1  # within 10 %

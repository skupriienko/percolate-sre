"""Tier 3: Hypothesis property-based tests."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from percolate_sre import compute_load_shedding, simulate_percolation, solve_occam_faults
from percolate_sre.rust_core import call_rust_percolate, find_worker_binary, simulate_percolation_py


@given(
    n_nodes=st.integers(min_value=1, max_value=10),
    p_fail=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    site_mode=st.booleans(),
    seed=st.integers(min_value=0, max_value=10_000),
)
@settings(max_examples=25, deadline=None)
def test_percolation_bounds_and_rust_parity(
    n_nodes: int, p_fail: float, site_mode: bool, seed: int
) -> None:
    edges = [(i, (i + 1) % n_nodes, 1.0) for i in range(max(0, n_nodes - 1))]
    py_res = simulate_percolation_py(n_nodes, edges, p_fail, site_mode, seed, 24)
    assert 0.0 <= py_res["p_c"] <= 1.0
    assert 0.0 <= py_res["survival_ratio"] <= 1.0
    assert 0.0 <= py_res["blast_probability"] <= 1.0

    if find_worker_binary() is not None:
        rust_res = call_rust_percolate(n_nodes, edges, p_fail, site_mode, seed, 24)
        assert rust_res == py_res


@given(
    load=st.floats(min_value=0.0, max_value=10000.0, allow_nan=False, allow_infinity=False),
    cap=st.floats(min_value=1.0, max_value=10000.0, allow_nan=False, allow_infinity=False),
    lat=st.floats(min_value=0.0, max_value=1000.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=30, deadline=None)
def test_shedding_invariants(load: float, cap: float, lat: float) -> None:
    plan = compute_load_shedding(load, cap, lat)
    assert 0.0 <= plan.overall_shed_fraction <= 0.95
    assert 0.0 <= plan.admitted_total_rps <= load + 1e-6


def test_occam_covers_all_reachable_symptoms() -> None:
    nodes = ["r1", "r2", "s1", "s2", "s3"]
    edges = [("r1", "s1"), ("r1", "s2"), ("r2", "s3")]
    sol = solve_occam_faults(nodes, edges, ["s1", "s2", "s3"])
    assert sol.min_fault_count == 2
    assert ("r1", "r2") in sol.fault_sets
    perc = simulate_percolation(nodes, edges, p_fail=0.1, trials=20)
    assert perc.node_count == 5

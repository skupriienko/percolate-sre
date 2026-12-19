"""Tier 5: Mutation-killing boundary tests for mutmut resilience."""

from __future__ import annotations

from percolate_sre import adapt_alerts, compute_load_shedding, rank_patient_zero, solve_occam_faults


def test_mutation_boundary_leidenfrost_exact_threshold() -> None:
    at_threshold = compute_load_shedding(
        current_load=1000.0,
        capacity=1000.0,
        latency_ms=60.0,
        baseline_latency_ms=20.0,
        leidenfrost_ratio=3.0,
    )
    assert at_threshold.leidenfrost_active is True
    assert at_threshold.retry_budget_multiplier == 0.0

    below_threshold = compute_load_shedding(
        current_load=1000.0,
        capacity=1000.0,
        latency_ms=59.9,
        baseline_latency_ms=20.0,
        leidenfrost_ratio=3.0,
    )
    assert below_threshold.leidenfrost_active is False
    assert below_threshold.retry_budget_multiplier == 0.5


def test_mutation_boundary_weber_jnd_and_timestamps() -> None:
    res = adapt_alerts([10.0, 20.0], baseline=10.0, k_weber=0.15, jnd_threshold=0.05)
    assert res.emitted_count == 1
    assert res.suppressed_count == 1

    # Timestamp violation penalizes later node
    nodes = ["early", "late", "symptom"]
    edges = [("early", "symptom"), ("late", "symptom")]
    ranked = rank_patient_zero(
        nodes,
        edges,
        ["symptom"],
        timestamps={"early": 1.0, "late": 50.0, "symptom": 10.0},
    )
    assert ranked[0].node == "early"
    assert ranked[0].score > ranked[1].score

    sol = solve_occam_faults(["a", "b"], [("a", "b")], ["b"], max_faults=1)
    assert sol.min_fault_count == 1

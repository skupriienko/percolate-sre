"""Unified SRE reliability report combining all 7 core engines."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .adapter import adapt_alerts
from .diagnosis import rank_patient_zero, solve_occam_faults
from .equilibrium import compute_load_shedding
from .percolator import simulate_percolation


def build_sre_report(
    nodes: Sequence[str],
    edges: Sequence[tuple[str, str] | tuple[str, str, float]],
    *,
    observed_symptoms: Sequence[str] = (),
    alert_series: Sequence[float] = (),
    p_fail: float = 0.2,
    mode: str = "bond",
    seed: int = 42,
    trials: int = 200,
    current_load: float = 1000.0,
    capacity: float = 1000.0,
    latency_ms: float = 20.0,
    baseline_latency_ms: float = 20.0,
    timestamps: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Run Percolator, Patient Zero, Occam, Weber-Fechner/Pulsar, and Le Chatelier/Leidenfrost."""
    perc = simulate_percolation(nodes, edges, p_fail=p_fail, mode=mode, seed=seed, trials=trials)
    pz = rank_patient_zero(nodes, edges, observed_symptoms, timestamps=timestamps)
    occam = solve_occam_faults(nodes, edges, observed_symptoms)
    adapt = adapt_alerts(alert_series)
    shed = compute_load_shedding(
        current_load,
        capacity,
        latency_ms,
        baseline_latency_ms=baseline_latency_ms,
    )
    return {
        "percolation": perc.to_dict(),
        "patient_zero": [c.to_dict() for c in pz],
        "occam": occam.to_dict(),
        "adaptation": adapt.to_dict(),
        "load_shedding": shed.to_dict(),
    }

"""percolate-sre: Percolation cascade simulator, Patient Zero ranker, alert adapter, and load shedder."""

from __future__ import annotations

from .adapter import adapt_alerts
from .diagnosis import rank_patient_zero, solve_occam_faults
from .equilibrium import compute_load_shedding
from .models import (
    AdaptationResult,
    OccamSolution,
    PatientZeroCandidate,
    PercolationResult,
    PulsarSpike,
    SheddingPlan,
    SheddingTier,
)
from .percolator import simulate_percolation
from .report import build_sre_report

__version__ = "1.0.1"

__all__ = [
    "AdaptationResult",
    "OccamSolution",
    "PatientZeroCandidate",
    "PercolationResult",
    "PulsarSpike",
    "SheddingPlan",
    "SheddingTier",
    "__version__",
    "adapt_alerts",
    "build_sre_report",
    "compute_load_shedding",
    "rank_patient_zero",
    "simulate_percolation",
    "solve_occam_faults",
]

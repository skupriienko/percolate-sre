"""Typed data models for percolate-sre."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class PercolationResult:
    """Result of SplitMix64 Monte-Carlo bond/site percolation simulation."""

    p_c: float
    survival_ratio: float
    blast_probability: float
    mean_lcc_size: float
    p_fail: float
    mode: str
    seed: int
    trials: int
    node_count: int
    edge_count: int
    backend: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PatientZeroCandidate:
    """Ranked root-cause candidate from Reverse SIR causal DAG analysis."""

    node: str
    score: float
    coverage: float
    reachable_symptoms: tuple[str, ...]
    mean_causal_distance: float
    amplification: float

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["reachable_symptoms"] = list(self.reachable_symptoms)
        return data


@dataclass(frozen=True)
class OccamSolution:
    """Parsimonious minimum-hitting-set fault explanation."""

    fault_sets: tuple[tuple[str, ...], ...]
    min_fault_count: int
    covered_symptoms: tuple[str, ...]
    uncovered_symptoms: tuple[str, ...]
    parsimony_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "fault_sets": [list(fs) for fs in self.fault_sets],
            "min_fault_count": self.min_fault_count,
            "covered_symptoms": list(self.covered_symptoms),
            "uncovered_symptoms": list(self.uncovered_symptoms),
            "parsimony_score": self.parsimony_score,
        }


@dataclass(frozen=True)
class PulsarSpike:
    """Derivative spike detected by the Pulsar detector."""

    index: int
    value: float
    first_derivative: float
    second_derivative: float
    z_score: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AdaptationResult:
    """Result of Weber-Fechner log-chatter suppression and Pulsar spike detection."""

    total_events: int
    emitted_count: int
    suppressed_count: int
    noise_reduction_ratio: float
    emitted_indices: tuple[int, ...]
    pulsar_spikes: tuple[PulsarSpike, ...]
    final_baseline: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_events": self.total_events,
            "emitted_count": self.emitted_count,
            "suppressed_count": self.suppressed_count,
            "noise_reduction_ratio": self.noise_reduction_ratio,
            "emitted_indices": list(self.emitted_indices),
            "pulsar_spikes": [sp.to_dict() for sp in self.pulsar_spikes],
            "final_baseline": self.final_baseline,
        }


@dataclass(frozen=True)
class SheddingTier:
    """Per-tier load-shedding quota."""

    tier: str
    shed_fraction: float
    admitted_rps: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SheddingPlan:
    """Le Chatelier & Leidenfrost equilibrium load-shedding plan."""

    current_load: float
    capacity: float
    latency_ms: float
    baseline_latency_ms: float
    latency_ratio: float
    overall_shed_fraction: float
    admitted_total_rps: float
    leidenfrost_active: bool
    retry_budget_multiplier: float
    tiers: tuple[SheddingTier, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "current_load": self.current_load,
            "capacity": self.capacity,
            "latency_ms": self.latency_ms,
            "baseline_latency_ms": self.baseline_latency_ms,
            "latency_ratio": self.latency_ratio,
            "overall_shed_fraction": self.overall_shed_fraction,
            "admitted_total_rps": self.admitted_total_rps,
            "leidenfrost_active": self.leidenfrost_active,
            "retry_budget_multiplier": self.retry_budget_multiplier,
            "tiers": [t.to_dict() for t in self.tiers],
        }

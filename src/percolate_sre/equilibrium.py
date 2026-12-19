"""#59 Le Chatelier equilibrium backpressure & #123 Leidenfrost retry-storm protection."""

from __future__ import annotations

from collections.abc import Mapping

from .models import SheddingPlan, SheddingTier

_DEFAULT_TIER_WEIGHTS: dict[str, float] = {
    "critical": 0.50,
    "standard": 0.30,
    "best_effort": 0.20,
}


def compute_load_shedding(
    current_load: float,
    capacity: float,
    latency_ms: float,
    *,
    baseline_latency_ms: float = 20.0,
    leidenfrost_ratio: float = 3.0,
    tier_shares: Mapping[str, float] | None = None,
) -> SheddingPlan:
    """Calculate Le Chatelier equilibrium load-shedding quotas and Leidenfrost retry cutoff."""
    load = max(0.0, float(current_load))
    cap = max(1e-9, float(capacity))
    lat = max(0.0, float(latency_ms))
    base_lat = max(1e-9, float(baseline_latency_ms))
    ratio = lat / base_lat
    leidenfrost_active = ratio >= float(leidenfrost_ratio)

    if load <= cap and ratio <= 1.5:
        overall_shed = 0.0
    else:
        overload_part = max(0.0, 1.0 - (cap / max(load, cap)))
        latency_part = 0.15 * max(0.0, ratio - 1.5)
        leidenfrost_boost = 0.10 if leidenfrost_active else 0.0
        overall_shed = min(0.95, overload_part + latency_part + leidenfrost_boost)

    if leidenfrost_active:
        retry_mult = 0.0
    elif ratio > 1.5:
        retry_mult = 0.5
    else:
        retry_mult = 1.0

    shares_raw = dict(tier_shares) if tier_shares is not None else dict(_DEFAULT_TIER_WEIGHTS)
    total_share = sum(max(0.0, float(v)) for v in shares_raw.values())
    if total_share <= 0.0:
        shares = dict(_DEFAULT_TIER_WEIGHTS)
    else:
        shares = {k: max(0.0, float(v)) / total_share for k, v in shares_raw.items()}

    # Shed best_effort first, then standard, then critical (water-filling)
    target_shed_rps = load * overall_shed
    remaining_shed = target_shed_rps
    shed_order = ("best_effort", "standard", "critical")
    ordered_keys = [k for k in shed_order if k in shares] + [
        k for k in shares if k not in shed_order
    ]

    tier_results: dict[str, SheddingTier] = {}
    for tier_name in ordered_keys:
        tier_load = load * shares[tier_name]
        if tier_load <= 0.0:
            tier_results[tier_name] = SheddingTier(
                tier=tier_name, shed_fraction=0.0, admitted_rps=0.0
            )
            continue
        shed_here = min(tier_load, remaining_shed)
        remaining_shed -= shed_here
        tier_results[tier_name] = SheddingTier(
            tier=tier_name,
            shed_fraction=round(shed_here / tier_load, 6),
            admitted_rps=round(tier_load - shed_here, 6),
        )

    ordered_tiers = tuple(tier_results[k] for k in shares)
    admitted_total = round(load * (1.0 - overall_shed), 6)
    return SheddingPlan(
        current_load=round(load, 6),
        capacity=round(cap, 6),
        latency_ms=round(lat, 6),
        baseline_latency_ms=round(base_lat, 6),
        latency_ratio=round(ratio, 6),
        overall_shed_fraction=round(overall_shed, 6),
        admitted_total_rps=admitted_total,
        leidenfrost_active=leidenfrost_active,
        retry_budget_multiplier=retry_mult,
        tiers=ordered_tiers,
    )

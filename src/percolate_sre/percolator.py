"""#41 Percolator: Deterministic SplitMix64 bond/site percolation on service DAGs."""

from __future__ import annotations

from collections.abc import Sequence

from .models import PercolationResult
from .rust_core import simulate_percolation_core


def _normalize_graph(
    nodes: Sequence[str],
    edges: Sequence[tuple[str, str] | tuple[str, str, float]],
) -> tuple[list[str], list[tuple[int, int, float]]]:
    seen: dict[str, int] = {}
    ordered_nodes: list[str] = []
    for name in nodes:
        if name not in seen:
            seen[name] = len(ordered_nodes)
            ordered_nodes.append(name)

    indexed_edges: list[tuple[int, int, float]] = []
    for edge in edges:
        if len(edge) == 2:
            src, dst = edge
            weight = 1.0
        else:
            src, dst, weight = edge[0], edge[1], float(edge[2])
        if src not in seen:
            seen[src] = len(ordered_nodes)
            ordered_nodes.append(src)
        if dst not in seen:
            seen[dst] = len(ordered_nodes)
            ordered_nodes.append(dst)
        indexed_edges.append((seen[src], seen[dst], float(weight)))
    return ordered_nodes, indexed_edges


def simulate_percolation(
    nodes: Sequence[str],
    edges: Sequence[tuple[str, str] | tuple[str, str, float]],
    *,
    p_fail: float = 0.2,
    mode: str = "bond",
    seed: int = 42,
    trials: int = 200,
) -> PercolationResult:
    """Simulate bond or site percolation on a service dependency graph."""
    if mode not in {"bond", "site"}:
        raise ValueError(f"mode must be 'bond' or 'site', got {mode!r}")
    if trials < 0:
        raise ValueError(f"trials must be non-negative, got {trials}")

    ordered_nodes, indexed_edges = _normalize_graph(nodes, edges)
    site_mode = mode == "site"
    metrics, backend = simulate_percolation_core(
        len(ordered_nodes),
        indexed_edges,
        float(p_fail),
        site_mode=site_mode,
        seed=int(seed),
        trials=int(trials),
    )
    return PercolationResult(
        p_c=metrics["p_c"],
        survival_ratio=metrics["survival_ratio"],
        blast_probability=metrics["blast_probability"],
        mean_lcc_size=metrics["mean_lcc_size"],
        p_fail=float(p_fail),
        mode=mode,
        seed=int(seed),
        trials=int(trials),
        node_count=len(ordered_nodes),
        edge_count=len(indexed_edges),
        backend=backend,
    )

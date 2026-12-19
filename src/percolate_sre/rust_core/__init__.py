"""Pure Safe Rust worker bridge with 1:1 Python SplitMix64 fallback."""

from __future__ import annotations

from .fallback import SplitMix64, simulate_percolation_py
from .worker import call_rust_percolate, close_worker, find_worker_binary, is_rust_disabled

__all__ = [
    "SplitMix64",
    "call_rust_percolate",
    "close_worker",
    "find_worker_binary",
    "is_rust_disabled",
    "simulate_percolation_core",
    "simulate_percolation_py",
]


def simulate_percolation_core(
    n_nodes: int,
    edges: list[tuple[int, int, float]],
    p_fail: float,
    site_mode: bool = False,
    seed: int = 42,
    trials: int = 200,
) -> tuple[dict[str, float], str]:
    """Run SplitMix64 percolation via Rust worker or 1:1 Python fallback."""
    rust_res = call_rust_percolate(n_nodes, edges, p_fail, site_mode, seed, trials)
    if rust_res is not None:
        return rust_res, "rust"
    return simulate_percolation_py(n_nodes, edges, p_fail, site_mode, seed, trials), "python"

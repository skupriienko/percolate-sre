"""Example 1: Deterministic SplitMix64 bond/site percolation cascade simulation."""

from __future__ import annotations

import json

from percolate_sre import simulate_percolation


def main() -> None:
    nodes = ["edge-gw", "auth", "billing", "orders", "inventory", "db-primary", "cache"]
    edges = [
        ("edge-gw", "auth", 1.0),
        ("edge-gw", "orders", 1.0),
        ("orders", "billing", 1.0),
        ("orders", "inventory", 1.0),
        ("auth", "cache", 0.8),
        ("billing", "db-primary", 1.0),
        ("inventory", "db-primary", 1.0),
    ]
    res = simulate_percolation(nodes, edges, p_fail=0.25, mode="bond", seed=42, trials=200)
    print(json.dumps(res.to_dict(), indent=2))


if __name__ == "__main__":
    main()

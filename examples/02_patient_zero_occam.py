"""Example 2: Reverse SIR Patient Zero ranking and Occam's Razor fault solver."""

from __future__ import annotations

import json

from percolate_sre import rank_patient_zero, solve_occam_faults


def main() -> None:
    nodes = ["db-primary", "auth", "billing", "orders", "checkout", "edge-gw"]
    edges = [
        ("db-primary", "auth", 1.0),
        ("db-primary", "billing", 1.0),
        ("auth", "orders", 1.0),
        ("billing", "checkout", 1.0),
        ("orders", "edge-gw", 1.0),
        ("checkout", "edge-gw", 1.0),
    ]
    symptoms = ["orders", "checkout", "edge-gw"]
    timestamps = {
        "db-primary": 10.0,
        "auth": 12.0,
        "billing": 13.0,
        "orders": 15.0,
        "checkout": 16.0,
        "edge-gw": 18.0,
    }

    ranked = rank_patient_zero(nodes, edges, symptoms, timestamps=timestamps)
    occam = solve_occam_faults(nodes, edges, symptoms)
    print(
        json.dumps(
            {
                "top_patient_zero": [c.to_dict() for c in ranked[:3]],
                "occam_solution": occam.to_dict(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

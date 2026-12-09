# Usage and Examples

## Python SDK

```python
from percolate_sre import (
    adapt_alerts,
    build_sre_report,
    compute_load_shedding,
    rank_patient_zero,
    simulate_percolation,
    solve_occam_faults,
)

nodes = ["db-primary", "auth", "billing", "orders", "edge-gw"]
edges = [
    ("db-primary", "auth", 1.0),
    ("db-primary", "billing", 1.0),
    ("auth", "orders", 1.0),
    ("orders", "edge-gw", 1.0),
]

perc = simulate_percolation(nodes, edges, p_fail=0.25, mode="bond", seed=42, trials=200)
ranked = rank_patient_zero(nodes, edges, ["orders", "edge-gw"])
occam = solve_occam_faults(nodes, edges, ["orders", "edge-gw"])
adapted = adapt_alerts([10.0, 10.1, 10.2, 45.0, 10.3], baseline=10.0)
plan = compute_load_shedding(1600.0, 1000.0, 85.0, baseline_latency_ms=20.0)
```

## CLI

```bash
percolate-sre percolate --graph service_dag.json --p-fail 0.25 --mode bond
percolate-sre diagnose --graph service_dag.json --symptoms orders,edge-gw
percolate-sre adapt --series 10.0,10.1,10.2,45.0,10.3 --baseline 10.0
percolate-sre shed --load 1600 --capacity 1000 --latency-ms 85
percolate-sre mcp
```

## Runnable Examples

See `examples/01_percolation_cascade.py`, `examples/02_patient_zero_occam.py`, and `examples/03_adapter_and_shedding.py`.

"""Example 3: Weber-Fechner alert adaptation, Pulsar spikes, and Le Chatelier load shedding."""

from __future__ import annotations

import json

from percolate_sre import adapt_alerts, compute_load_shedding


def main() -> None:
    series = [10.0, 10.2, 10.1, 10.3, 10.2, 10.1, 48.0, 11.0, 10.5, 10.4]
    adapted = adapt_alerts(series, baseline=10.0)
    plan = compute_load_shedding(
        current_load=1600.0, capacity=1000.0, latency_ms=95.0, baseline_latency_ms=20.0
    )
    print(json.dumps({"adaptation": adapted.to_dict(), "shedding_plan": plan.to_dict()}, indent=2))


if __name__ == "__main__":
    main()

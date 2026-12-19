"""Tier 4: Deterministic fuzz tests for malformed inputs and RPC error paths."""

from __future__ import annotations

from percolate_sre import (
    adapt_alerts,
    compute_load_shedding,
    rank_patient_zero,
    simulate_percolation,
)
from percolate_sre.mcp_server import handle_rpc_request


def test_fuzz_degenerate_graphs_and_series() -> None:
    # Cyclic graph with self-loops and out-of-range weights
    nodes = ["a", "b"]
    edges = [("a", "a", -5.0), ("a", "b", 99.0), ("b", "a", 0.5)]
    res = simulate_percolation(nodes, edges, p_fail=2.5, trials=10)
    assert 0.0 <= res.survival_ratio <= 1.0

    # Constant series should never divide by zero in Pulsar
    adapted = adapt_alerts([42.0] * 20, baseline=42.0)
    assert adapted.pulsar_spikes == ()
    assert adapted.suppressed_count == 20

    # Zero capacity & zero baseline latency clamped safely
    plan = compute_load_shedding(100.0, 0.0, 50.0, baseline_latency_ms=0.0)
    assert plan.leidenfrost_active is True

    # Unknown symptoms ignored cleanly
    assert rank_patient_zero(nodes, edges, ["nonexistent"]) == []


def test_fuzz_malformed_mcp_requests() -> None:
    unknown_method = handle_rpc_request({"jsonrpc": "2.0", "id": 99, "method": "nope"})
    assert unknown_method is not None and unknown_method["error"]["code"] == -32601

    notif = handle_rpc_request({"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert notif is None

    bad_tool = handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 100,
            "method": "tools/call",
            "params": {"name": "missing_tool", "arguments": {}},
        }
    )
    assert bad_tool is not None and bad_tool["result"]["isError"] is True

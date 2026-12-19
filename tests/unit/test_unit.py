"""Tier 1: Unit tests for all percolate-sre engines, CLI, and MCP server."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from percolate_sre import (
    adapt_alerts,
    build_sre_report,
    compute_load_shedding,
    rank_patient_zero,
    simulate_percolation,
    solve_occam_faults,
)
from percolate_sre.cli import main as cli_main
from percolate_sre.mcp_server import MAX_MCP_CHARS, TOOLS, handle_rpc_request
from percolate_sre.rust_core import SplitMix64, simulate_percolation_py


def test_splitmix64_determinism() -> None:
    r1 = SplitMix64(42)
    r2 = SplitMix64(42)
    assert [r1.next_u64() for _ in range(5)] == [r2.next_u64() for _ in range(5)]
    val = r1.next_f64()
    assert 0.0 <= val < 1.0


def test_percolation_validation_and_empty() -> None:
    with pytest.raises(ValueError, match="mode"):
        simulate_percolation(["a"], [], mode="invalid")
    with pytest.raises(ValueError, match="trials"):
        simulate_percolation(["a"], [], trials=-1)

    empty_res = simulate_percolation([], [], p_fail=0.2, trials=10)
    assert empty_res.p_c == 0.0
    assert empty_res.survival_ratio == 0.0

    zero_trials = simulate_percolation(["a", "b"], [("a", "b")], trials=0)
    assert zero_trials.mean_lcc_size == 0.0


def test_percolation_bond_and_site_modes() -> None:
    nodes = ["a", "b", "c", "d"]
    edges = [("a", "b"), ("b", "c"), ("c", "d")]
    bond_zero = simulate_percolation(nodes, edges, p_fail=0.0, mode="bond", seed=7, trials=32)
    assert bond_zero.survival_ratio == 1.0
    assert bond_zero.blast_probability == 0.0

    site_all = simulate_percolation(nodes, edges, p_fail=1.0, mode="site", seed=7, trials=32)
    assert site_all.survival_ratio == 0.0
    assert site_all.blast_probability == 1.0


def test_patient_zero_and_occam() -> None:
    nodes = ["db", "auth", "api", "web"]
    edges = [("db", "auth"), ("auth", "api"), ("api", "web")]
    symptoms = ["api", "web"]
    ranked = rank_patient_zero(
        nodes,
        edges,
        symptoms,
        timestamps={"db": 1.0, "auth": 2.0, "api": 3.0, "web": 4.0},
    )
    assert ranked[0].node == "db"
    assert ranked[0].coverage == 1.0

    occam = solve_occam_faults(nodes, edges, symptoms, max_faults=3)
    assert occam.min_fault_count == 1
    assert ("db",) in occam.fault_sets
    assert occam.uncovered_symptoms == ()


def test_patient_zero_and_occam_empty() -> None:
    assert rank_patient_zero([], [], ["a"]) == []
    sol = solve_occam_faults(["a"], [], [])
    assert sol.min_fault_count == 0
    assert sol.parsimony_score == 1.0


def test_adapt_alerts_suppresses_chatter_and_catches_pulsar() -> None:
    assert adapt_alerts([]).total_events == 0
    series = [10.0, 10.1, 10.0, 10.1, 10.0, 10.1, 55.0, 10.2, 10.1, 10.0]
    res = adapt_alerts(series, baseline=10.0, k_weber=0.15, jnd_threshold=0.05, z_threshold=2.0)
    assert res.suppressed_count >= 5
    assert res.noise_reduction_ratio > 0.4
    assert any(sp.index == 6 for sp in res.pulsar_spikes)


def test_load_shedding_le_chatelier_and_leidenfrost() -> None:
    normal = compute_load_shedding(800.0, 1000.0, 18.0, baseline_latency_ms=20.0)
    assert normal.overall_shed_fraction == 0.0
    assert not normal.leidenfrost_active
    assert normal.retry_budget_multiplier == 1.0

    storm = compute_load_shedding(
        1800.0, 1000.0, 90.0, baseline_latency_ms=20.0, leidenfrost_ratio=3.0
    )
    assert storm.leidenfrost_active
    assert storm.retry_budget_multiplier == 0.0
    assert 0.0 < storm.overall_shed_fraction <= 0.95
    assert math.isclose(
        sum(t.admitted_rps for t in storm.tiers),
        storm.admitted_total_rps,
        rel_tol=1e-4,
        abs_tol=1e-2,
    )


def test_build_sre_report_and_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    graph_file = tmp_path / "graph.json"
    graph_file.write_text(
        json.dumps({"nodes": ["a", "b", "c"], "edges": [["a", "b"], ["b", "c"]]}),
        encoding="utf-8",
    )
    assert cli_main(["percolate", "--graph", str(graph_file), "--trials", "20"]) == 0
    assert cli_main(["diagnose", "--graph", str(graph_file), "--symptoms", "b,c"]) == 0
    assert cli_main(["adapt", "--series", "10,10.1,40,10"]) == 0
    assert cli_main(["shed", "--load", "1500", "--capacity", "1000", "--latency-ms", "80"]) == 0
    captured = capsys.readouterr().out
    assert "survival_ratio" in captured
    assert "leidenfrost_active" in captured

    rep = build_sre_report(
        ["a", "b"], [("a", "b")], observed_symptoms=["b"], alert_series=[1.0, 5.0]
    )
    assert "percolation" in rep and "load_shedding" in rep


def test_mcp_rpc_all_six_tools() -> None:
    assert len(TOOLS) == 6
    init_resp = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_resp is not None and init_resp["result"]["serverInfo"]["name"] == "percolate-sre"

    list_resp = handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert list_resp is not None and len(list_resp["result"]["tools"]) == 6

    calls = [
        ("percolate_simulate", {"nodes": ["a", "b"], "edges": [["a", "b"]], "trials": 20}),
        (
            "percolate_patient_zero",
            {"nodes": ["a", "b"], "edges": [["a", "b"]], "observed_symptoms": ["b"]},
        ),
        (
            "percolate_occam_solve",
            {"nodes": ["a", "b"], "edges": [["a", "b"]], "observed_symptoms": ["b"]},
        ),
        ("percolate_adapt_alerts", {"series": [1.0, 1.05, 10.0, 1.1]}),
        ("percolate_shed_load", {"current_load": 1400, "capacity": 1000, "latency_ms": 75}),
        (
            "percolate_report",
            {"nodes": ["a", "b"], "edges": [["a", "b"]], "observed_symptoms": ["b"]},
        ),
    ]
    for idx, (tool_name, tool_args) in enumerate(calls, start=10):
        resp = handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": idx,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": tool_args},
            }
        )
        assert resp is not None
        assert resp["result"]["isError"] is False
        assert len(resp["result"]["content"][0]["text"]) <= MAX_MCP_CHARS

    # Fallback deterministic check on direct Python fallback
    py_res = simulate_percolation_py(2, [(0, 1, 1.0)], 0.2, False, 42, 20)
    assert 0.0 <= py_res["p_c"] <= 1.0

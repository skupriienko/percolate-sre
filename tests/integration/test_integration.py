"""Tier 2: Integration tests for Rust vs Python 1:1 bit-identical parity and stdio MCP."""

from __future__ import annotations

import json
import os
import subprocess  # nosec B404
import sys
from pathlib import Path

import pytest

from percolate_sre.rust_core import (
    call_rust_percolate,
    close_worker,
    find_worker_binary,
    simulate_percolation_py,
)


def test_rust_python_bit_identical_parity(monkeypatch: pytest.MonkeyPatch) -> None:
    binary = find_worker_binary()
    if binary is None:
        pytest.skip("Rust worker binary not built")

    edges = [(0, 1, 1.0), (1, 2, 0.8), (2, 3, 1.0), (0, 3, 0.5), (3, 4, 1.0)]
    for site_mode in (False, True):
        for p_fail in (0.0, 0.15, 0.45, 0.85, 1.0):
            rust_out = call_rust_percolate(5, edges, p_fail, site_mode, 42, 64)
            py_out = simulate_percolation_py(5, edges, p_fail, site_mode, 42, 64)
            assert rust_out is not None
            assert rust_out == py_out

    monkeypatch.setenv("PERCOLATE_DISABLE_RUST", "1")
    assert call_rust_percolate(5, edges, 0.2, False, 42, 32) is None
    close_worker()


def test_mcp_stdio_subprocess() -> None:
    reqs = [
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "percolate_shed_load",
                    "arguments": {"current_load": 1500, "capacity": 1000, "latency_ms": 80},
                },
            }
        ),
    ]
    src_dir = str(Path(__file__).resolve().parents[2] / "src")
    env = {**os.environ, "PYTHONPATH": src_dir}
    proc = subprocess.run(  # nosec B603
        [sys.executable, "-m", "percolate_sre.mcp_server"],
        input="\n".join(reqs) + "\n",
        text=True,
        capture_output=True,
        env=env,
        timeout=10,
        check=True,
    )
    lines = [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]
    assert len(lines) == 3
    assert lines[0]["id"] == 1
    assert len(lines[1]["result"]["tools"]) == 6
    assert lines[2]["result"]["isError"] is False

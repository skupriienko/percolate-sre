"""Stdio JSON-RPC 2.0 MCP server for percolate-sre (6 tools, MAX_MCP_CHARS=8000)."""

from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from typing import Any

from .adapter import adapt_alerts
from .diagnosis import rank_patient_zero, solve_occam_faults
from .equilibrium import compute_load_shedding
from .percolator import simulate_percolation
from .report import build_sre_report

MAX_MCP_CHARS = 8000
SERVER_NAME = "percolate-sre"
SERVER_VERSION = "1.0.1"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "percolate_simulate",
        "description": "Simulate SplitMix64 bond/site percolation on a service dependency DAG.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "nodes": {"type": "array", "items": {"type": "string"}},
                "edges": {
                    "type": "array",
                    "items": {"type": "array"},
                },
                "p_fail": {"type": "number", "default": 0.2},
                "mode": {"type": "string", "enum": ["bond", "site"], "default": "bond"},
                "seed": {"type": "integer", "default": 42},
                "trials": {"type": "integer", "default": 200},
            },
            "required": ["nodes", "edges"],
        },
    },
    {
        "name": "percolate_patient_zero",
        "description": "Rank causal DAG root-cause candidates using Reverse SIR reachability.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "nodes": {"type": "array", "items": {"type": "string"}},
                "edges": {"type": "array", "items": {"type": "array"}},
                "observed_symptoms": {"type": "array", "items": {"type": "string"}},
                "timestamps": {"type": "object"},
            },
            "required": ["nodes", "edges", "observed_symptoms"],
        },
    },
    {
        "name": "percolate_occam_solve",
        "description": "Find parsimonious minimum-hitting-set fault explanations for observed symptoms.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "nodes": {"type": "array", "items": {"type": "string"}},
                "edges": {"type": "array", "items": {"type": "array"}},
                "observed_symptoms": {"type": "array", "items": {"type": "string"}},
                "max_faults": {"type": "integer", "default": 4},
            },
            "required": ["nodes", "edges", "observed_symptoms"],
        },
    },
    {
        "name": "percolate_adapt_alerts",
        "description": "Suppress log chatter via Weber-Fechner adaptation and detect Pulsar derivative spikes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "series": {"type": "array", "items": {"type": "number"}},
                "baseline": {"type": "number", "default": 1.0},
                "k_weber": {"type": "number", "default": 0.15},
                "jnd_threshold": {"type": "number", "default": 0.05},
                "z_threshold": {"type": "number", "default": 2.5},
            },
            "required": ["series"],
        },
    },
    {
        "name": "percolate_shed_load",
        "description": "Compute Le Chatelier backpressure shedding quotas and Leidenfrost retry-storm cutoff.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "current_load": {"type": "number"},
                "capacity": {"type": "number"},
                "latency_ms": {"type": "number"},
                "baseline_latency_ms": {"type": "number", "default": 20.0},
                "leidenfrost_ratio": {"type": "number", "default": 3.0},
            },
            "required": ["current_load", "capacity", "latency_ms"],
        },
    },
    {
        "name": "percolate_report",
        "description": "Run all 7 BWI reliability engines and return a unified SRE diagnostic report.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "nodes": {"type": "array", "items": {"type": "string"}},
                "edges": {"type": "array", "items": {"type": "array"}},
                "observed_symptoms": {"type": "array", "items": {"type": "string"}},
                "alert_series": {"type": "array", "items": {"type": "number"}},
                "p_fail": {"type": "number", "default": 0.2},
                "mode": {"type": "string", "enum": ["bond", "site"], "default": "bond"},
                "seed": {"type": "integer", "default": 42},
                "trials": {"type": "integer", "default": 200},
                "current_load": {"type": "number", "default": 1000.0},
                "capacity": {"type": "number", "default": 1000.0},
                "latency_ms": {"type": "number", "default": 20.0},
                "baseline_latency_ms": {"type": "number", "default": 20.0},
            },
            "required": ["nodes", "edges"],
        },
    },
]


def _parse_edges(raw_edges: Sequence[Sequence[Any]]) -> list[tuple[str, str, float]]:
    parsed: list[tuple[str, str, float]] = []
    for item in raw_edges:
        if len(item) >= 3:
            parsed.append((str(item[0]), str(item[1]), float(item[2])))
        elif len(item) == 2:
            parsed.append((str(item[0]), str(item[1]), 1.0))
    return parsed


def _truncate_text(text: str, limit: int = MAX_MCP_CHARS) -> str:
    if len(text) <= limit:
        return text
    suffix = "...[truncated]"
    return text[: max(0, limit - len(suffix))] + suffix


def call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Dispatch a single MCP tool call and return a bounded JSON-serializable dict."""
    if name == "percolate_simulate":
        res = simulate_percolation(
            [str(n) for n in args.get("nodes", [])],
            _parse_edges(args.get("edges", [])),
            p_fail=float(args.get("p_fail", 0.2)),
            mode=str(args.get("mode", "bond")),
            seed=int(args.get("seed", 42)),
            trials=int(args.get("trials", 200)),
        )
        return res.to_dict()
    if name == "percolate_patient_zero":
        ts_raw = args.get("timestamps")
        ts = {str(k): float(v) for k, v in ts_raw.items()} if isinstance(ts_raw, dict) else None
        ranked = rank_patient_zero(
            [str(n) for n in args.get("nodes", [])],
            _parse_edges(args.get("edges", [])),
            [str(s) for s in args.get("observed_symptoms", [])],
            timestamps=ts,
        )
        return {"candidates": [c.to_dict() for c in ranked]}
    if name == "percolate_occam_solve":
        sol = solve_occam_faults(
            [str(n) for n in args.get("nodes", [])],
            _parse_edges(args.get("edges", [])),
            [str(s) for s in args.get("observed_symptoms", [])],
            max_faults=int(args.get("max_faults", 4)),
        )
        return sol.to_dict()
    if name == "percolate_adapt_alerts":
        adapted = adapt_alerts(
            [float(x) for x in args.get("series", [])],
            baseline=float(args.get("baseline", 1.0)),
            k_weber=float(args.get("k_weber", 0.15)),
            jnd_threshold=float(args.get("jnd_threshold", 0.05)),
            z_threshold=float(args.get("z_threshold", 2.5)),
        )
        return adapted.to_dict()
    if name == "percolate_shed_load":
        plan = compute_load_shedding(
            float(args["current_load"]),
            float(args["capacity"]),
            float(args["latency_ms"]),
            baseline_latency_ms=float(args.get("baseline_latency_ms", 20.0)),
            leidenfrost_ratio=float(args.get("leidenfrost_ratio", 3.0)),
        )
        return plan.to_dict()
    if name == "percolate_report":
        return build_sre_report(
            [str(n) for n in args.get("nodes", [])],
            _parse_edges(args.get("edges", [])),
            observed_symptoms=[str(s) for s in args.get("observed_symptoms", [])],
            alert_series=[float(x) for x in args.get("alert_series", [])],
            p_fail=float(args.get("p_fail", 0.2)),
            mode=str(args.get("mode", "bond")),
            seed=int(args.get("seed", 42)),
            trials=int(args.get("trials", 200)),
            current_load=float(args.get("current_load", 1000.0)),
            capacity=float(args.get("capacity", 1000.0)),
            latency_ms=float(args.get("latency_ms", 20.0)),
            baseline_latency_ms=float(args.get("baseline_latency_ms", 20.0)),
        )
    raise KeyError(f"Unknown tool: {name}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Handle one JSON-RPC 2.0 request object and return a response (or None for notifications)."""
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        tool_args = params.get("arguments") or {}
        try:
            payload = call_tool(tool_name, tool_args)
            text = _truncate_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": text}], "isError": False},
            }
        except (KeyError, TypeError, ValueError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": _truncate_text(f"Error: {exc}")}],
                    "isError": True,
                },
            }
    if req_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    """Run the Stdio JSON-RPC 2.0 MCP server loop."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_rpc_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

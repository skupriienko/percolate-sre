"""CLI entrypoint for percolate-sre (percolate, diagnose, adapt, shed, mcp)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .adapter import adapt_alerts
from .diagnosis import rank_patient_zero, solve_occam_faults
from .equilibrium import compute_load_shedding
from .mcp_server import main as mcp_main
from .percolator import simulate_percolation


def _load_graph_json(path_str: str) -> tuple[list[str], list[tuple[str, str, float]]]:
    data = json.loads(Path(path_str).read_text(encoding="utf-8"))
    nodes = [str(n) for n in data.get("nodes", [])]
    edges: list[tuple[str, str, float]] = []
    for item in data.get("edges", []):
        if len(item) >= 3:
            edges.append((str(item[0]), str(item[1]), float(item[2])))
        elif len(item) == 2:
            edges.append((str(item[0]), str(item[1]), 1.0))
    return nodes, edges


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="percolate-sre",
        description="Deterministic percolation cascade simulator, Patient-Zero ranker, alert adapter, and load shedder.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_perc = sub.add_parser(
        "percolate", help="Simulate SplitMix64 bond/site percolation on a service DAG."
    )
    p_perc.add_argument("--graph", required=True, help="Path to graph JSON {nodes, edges}.")
    p_perc.add_argument("--p-fail", type=float, default=0.2, help="Failure probability in [0, 1].")
    p_perc.add_argument("--mode", choices=["bond", "site"], default="bond")
    p_perc.add_argument("--seed", type=int, default=42)
    p_perc.add_argument("--trials", type=int, default=200)

    p_diag = sub.add_parser(
        "diagnose", help="Rank Patient Zero candidates and solve Occam fault sets."
    )
    p_diag.add_argument("--graph", required=True, help="Path to graph JSON {nodes, edges}.")
    p_diag.add_argument(
        "--symptoms", required=True, help="Comma-separated symptomatic service names."
    )
    p_diag.add_argument("--max-faults", type=int, default=4)

    p_adapt = sub.add_parser(
        "adapt", help="Suppress log chatter and detect Pulsar derivative spikes."
    )
    p_adapt.add_argument(
        "--series", required=True, help="Comma-separated numeric metric/alert values."
    )
    p_adapt.add_argument("--baseline", type=float, default=1.0)
    p_adapt.add_argument("--k-weber", type=float, default=0.15)
    p_adapt.add_argument("--jnd-threshold", type=float, default=0.05)
    p_adapt.add_argument("--z-threshold", type=float, default=2.5)

    p_shed = sub.add_parser("shed", help="Compute Le Chatelier & Leidenfrost load-shedding quotas.")
    p_shed.add_argument("--load", type=float, required=True, help="Current request load (RPS).")
    p_shed.add_argument("--capacity", type=float, required=True, help="Service capacity (RPS).")
    p_shed.add_argument(
        "--latency-ms", type=float, required=True, help="Observed p99 latency (ms)."
    )
    p_shed.add_argument("--baseline-latency-ms", type=float, default=20.0)
    p_shed.add_argument("--leidenfrost-ratio", type=float, default=3.0)

    sub.add_parser("mcp", help="Start the Stdio JSON-RPC 2.0 MCP server.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "mcp":
        return mcp_main()

    out: dict[str, Any]
    if args.command == "percolate":
        nodes, edges = _load_graph_json(args.graph)
        res = simulate_percolation(
            nodes,
            edges,
            p_fail=args.p_fail,
            mode=args.mode,
            seed=args.seed,
            trials=args.trials,
        )
        out = res.to_dict()
    elif args.command == "diagnose":
        nodes, edges = _load_graph_json(args.graph)
        symptoms = [s.strip() for s in args.symptoms.split(",") if s.strip()]
        pz = rank_patient_zero(nodes, edges, symptoms)
        occam = solve_occam_faults(nodes, edges, symptoms, max_faults=args.max_faults)
        out = {
            "patient_zero": [c.to_dict() for c in pz],
            "occam": occam.to_dict(),
        }
    elif args.command == "adapt":
        series = [float(x.strip()) for x in args.series.split(",") if x.strip()]
        adapted = adapt_alerts(
            series,
            baseline=args.baseline,
            k_weber=args.k_weber,
            jnd_threshold=args.jnd_threshold,
            z_threshold=args.z_threshold,
        )
        out = adapted.to_dict()
    elif args.command == "shed":
        plan = compute_load_shedding(
            args.load,
            args.capacity,
            args.latency_ms,
            baseline_latency_ms=args.baseline_latency_ms,
            leidenfrost_ratio=args.leidenfrost_ratio,
        )
        out = plan.to_dict()
    else:
        parser.error(f"Unknown command: {args.command}")

    sys.stdout.write(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

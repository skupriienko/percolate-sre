# percolate-sre

Distributed outages fail in nonlinear phase transitions: one overloaded dependency triggers retry storms, alert floods, and cascading collapse before static thresholds fire. `percolate-sre` predicts cascade thresholds, isolates Patient Zero, suppresses log chatter, and computes equilibrium load-shedding quotas in zero-dependency Python and Pure Safe Rust.

See [spec.md](spec.md) (and [docs/spec.md](docs/spec.md)) for the formal contract, [docs/ARCHITECTURE_AND_RATIONALE.md](docs/ARCHITECTURE_AND_RATIONALE.md) for internals, and [docs/USAGE_AND_EXAMPLES.md](docs/USAGE_AND_EXAMPLES.md) for recipes.

---

## The Problem

Distributed cascade failure modes addressed by `percolate-sre` are summarized below.

## User & Customer Pain Points Solved

| Pain Point | How `percolate-sre` Solves It |
| :--- | :--- |
| **Blind cascade blast radius before an outage** | SplitMix64 bond/site Monte-Carlo percolation computes the critical threshold `p_c`, giant-component survival ratio, and cascade blast probability bit-identically in Rust and Python. |
| **Root-cause guesswork across 50+ firing alerts** | Reverse SIR `patient_zero` ranking and Occam's Razor minimum-hitting-set solver pinpoint the smallest upstream fault set explaining all observed symptoms. |
| **On-call alert fatigue from repetitive log chatter** | Weber-Fechner neural adaptation suppresses below-JND noise while the Pulsar `dx/dt` / `d2x/dt2` detector catches sharp derivative spikes early. |
| **Retry storms turning latency spikes into total outages** | Le Chatelier backpressure quotas shed `best_effort` traffic first, while Leidenfrost detection cuts non-critical retries when latency crosses the thrashing boundary. |

---

## Installation

```bash
pip install percolate-sre
# Optional: build the Pure Safe Rust worker (#![forbid(unsafe_code)])
cargo build --release --manifest-path rust/Cargo.toml
```

---

## Quickstart

Run `percolate-sre` via the CLI, Python SDK, or MCP server below.

## Quickstart: CLI, Python SDK, and MCP

Choose your preferred integration surface below.

### CLI

```bash
percolate-sre percolate --graph service_dag.json --p-fail 0.25 --mode bond
percolate-sre diagnose --graph service_dag.json --symptoms orders,edge-gw
percolate-sre adapt --series 10.0,10.1,10.2,48.0,10.3 --baseline 10.0
percolate-sre shed --load 1600 --capacity 1000 --latency-ms 90
```

### Python SDK

```python
from percolate_sre import (
    adapt_alerts,
    compute_load_shedding,
    rank_patient_zero,
    simulate_percolation,
    solve_occam_faults,
)

nodes = ["db-primary", "auth", "orders", "edge-gw"]
edges = [("db-primary", "auth", 1.0), ("auth", "orders", 1.0), ("orders", "edge-gw", 1.0)]

perc = simulate_percolation(nodes, edges, p_fail=0.25, mode="bond", seed=42, trials=200)
root = rank_patient_zero(nodes, edges, ["orders", "edge-gw"])
occam = solve_occam_faults(nodes, edges, ["orders", "edge-gw"])
adapted = adapt_alerts([10.0, 10.1, 48.0, 10.2], baseline=10.0)
plan = compute_load_shedding(1600.0, 1000.0, 90.0, baseline_latency_ms=20.0)
```

### Stdio JSON-RPC 2.0 MCP Server (`percolate-sre-mcp`)

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"percolate_shed_load","arguments":{"current_load":1600,"capacity":1000,"latency_ms":90}}}
```

Available MCP tools (`MAX_MCP_CHARS = 8000`): `percolate_simulate`, `percolate_patient_zero`, `percolate_occam_solve`, `percolate_adapt_alerts`, `percolate_shed_load`, and `percolate_report`.

---

## Competitive Comparison Matrix

| Capability | `percolate-sre` | `Sloth` | `Pyrra` | `OpenSLO` | `Chaos Mesh` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Bond/site percolation (`p_c`) | Yes (SplitMix64 + Rust) | No | No | No | No |
| Patient-Zero & Occam fault rank | Yes (`diagnosis.py`) | No | No | No | No |
| Weber-Fechner + Pulsar adaptation | Yes (`adapter.py`) | Burn-rate rules | Burn-rate UI | Spec schema | No |
| Le Chatelier load-shedding quotas | Yes (`equilibrium.py`) | No | No | No | No |
| CLI & MCP stdio (`MAX_MCP_CHARS=8000`) | Built-in (6 tools) | CLI / K8s op | K8s op + UI | Spec CLI | K8s operator |
| Runtime dependencies | `0` (stdlib) | Go / Prom | Go / Prom | Go / YAML | K8s cluster |

## When NOT to Use

- **Do NOT use `percolate-sre` as a live chaos-injection agent** that mutates Kubernetes pods, iptables, or production traffic; use **`kintsugi-chaos`** for controlled fault injection.
- **Do NOT use `percolate-sre` as an inline OpenTelemetry collector or sidecar proxy**; use **`otel-breaker`** for live OTLP telemetry ingestion and runtime circuit-breaking enforcement.
- **Do NOT use `percolate-sre` for distributed tracing storage**; feed it dependency DAGs and metric slices exported from your existing observability stack.

---

## License

Open-Core Dual-Contour Model: core engine and CLI are licensed under **Apache-2.0** ([LICENSE](LICENSE), [NOTICE](NOTICE)). Commercial fleet/enterprise tiers are governed by [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md).

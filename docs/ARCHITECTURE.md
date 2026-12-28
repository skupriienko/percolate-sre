# Architecture: percolate-sre

This document specifies the internal architecture, SplitMix64 percolation simulator, Reverse SIR Patient-Zero & Occam fault ranker, Weber-Fechner/Pulsar alert adapter, Le Chatelier load-shedding controller, dual-plane Python/Rust parity contract, MCP server (`percolate-sre-mcp`), and AIAG-VDA FMEA for `percolate-sre` (`v1.0.1`).

---

## 1. Architectural Overview

`percolate-sre` is a **zero-runtime-dependency Python (`>=3.10`) and Pure Safe Rust SRE modeling engine** (`dependencies = []` in `pyproject.toml`). It ingests dependency DAGs and metric slices exported from existing observability stacks to predict cascading failure thresholds (`p_c`), isolate root causes across noisy alert storms, suppress repetitive log chatter, and calculate equilibrium load-shedding quotas.

---

## 2. End-to-End Resilience Modeling Pipeline

```text
  +----------------------------+     +----------------------------+
  | Service DAG + Symptoms +   | --> | cli.py (percolate-sre) /   |
  | Metric Series + Load       |     | mcp_server.py (6 tools)    |
  +----------------------------+     +----------------------------+
                                                  |
          +-------------------+-------------------+-------------------+
          v                   v                   v                   v
  +---------------+   +---------------+   +---------------+   +---------------+
  | percolator.py |   | diagnosis.py  |   | adapter.py    |   | equilibrium.py|
  | SplitMix64    |   | Reverse SIR   |   | Weber-Fechner |   | Le Chatelier  |
  | bond/site p_c |   | Patient-Zero  |   | + Pulsar      |   | load shed &   |
  | Monte-Carlo   |   | & Occam MHS   |   | dx/dt spikes  |   | Leidenfrost   |
  +-------+-------+   +-------+-------+   +-------+-------+   +-------+-------+
          |                   |                   |                   |
          +-------------------+-------------------+-------------------+
                                                  |
                                                  v
                                     +----------------------------+
                                     | report.py + models.py      |
                                     | rust_core/ (Safe Rust +    |
                                     | 1:1 Python Fallback Parity)|
                                     +----------------------------+
```

---

## 3. Core Module Responsibilities (`src/percolate_sre/`)

| Module | Key Symbols / Responsibility |
| :--- | :--- |
| `src/percolate_sre/percolator.py` | `simulate_percolation()` — SplitMix64 bond/site Monte-Carlo percolation computing critical threshold `p_c`, giant-component survival ratio, and cascade blast probability. |
| `src/percolate_sre/diagnosis.py` | `rank_patient_zero()`, `solve_occam_faults()` — Reverse SIR root-cause ranking and Occam's Razor minimum-hitting-set fault solver over observed symptoms. |
| `src/percolate_sre/adapter.py` | `adapt_alerts()` — Weber-Fechner neural adaptation suppressing below-JND alert chatter while Pulsar `dx/dt` / `d2x/dt2` detects sharp derivative spikes. |
| `src/percolate_sre/equilibrium.py` | `compute_load_shedding()` — Le Chatelier backpressure quotas shedding `best_effort` traffic first, plus Leidenfrost retry-thrashing detection. |
| `src/percolate_sre/report.py` & `models.py` | Typed domain dataclasses and deterministic composite report formatting (`percolate_report`). |
| `src/percolate_sre/cli.py` | `percolate-sre` CLI entrypoint (`percolate`, `diagnose`, `adapt`, `shed`). |
| `src/percolate_sre/mcp_server.py` | `percolate-sre-mcp` Stdio JSON-RPC 2.0 server (`MAX_MCP_CHARS = 8000`) exposing `percolate_simulate`, `percolate_patient_zero`, `percolate_occam_solve`, `percolate_adapt_alerts`, `percolate_shed_load`, and `percolate_report`. |
| `src/percolate_sre/rust_core/` | Optional Pure Safe Rust (`#![forbid(unsafe_code)]`) worker bridge with bit-identical pure-Python fallback. |

---

## 4. Mathematical & Safety Invariants

1. **Seeded Determinism (SplitMix64):** Identical graphs, modes (`bond`/`site`), `p_fail`, `trials`, and `seed` produce bit-identical percolation outcomes in both Rust and Python.
2. **Minimum Hitting Set Parsimony:** `solve_occam_faults()` returns the smallest upstream fault set explaining all observed symptoms rather than listing every noisy downstream service.
3. **Derivative Sensitivity:** `adapt_alerts()` suppresses steady baseline noise below the just-noticeable difference (JND) while preserving sudden `dx/dt` / `d2x/dt2` excursions.
4. **Priority-Ordered Shedding:** `compute_load_shedding()` sheds `best_effort` load before impacting higher-priority tiers.
5. **Bounded MCP Output:** `percolate-sre-mcp` enforces `MAX_MCP_CHARS = 8000` to prevent harness truncation.

---

## 5. AIAG-VDA Failure Mode & Effects Analysis (FMEA)

| Failure Mode | Potential Effect | Root Cause | Severity | Mitigation | Verification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Unmodeled cascade threshold | Sudden total blackout | Static alert thresholds | Critical | `simulate_percolation()` (`p_c`) | Seeded MC tests |
| Alert-storm root-cause blindspot | Slow MTTR | 50+ downstream pages | High | `rank_patient_zero()` + Occam MHS | DAG fixture tests |
| Repetitive log chatter | On-call fatigue | Below-JND oscillations | Medium | Weber-Fechner adaptation (`adapter.py`) | Series unit tests |
| Retry-storm thrashing | Collapse under overload | Unbounded retries | Critical | Le Chatelier + Leidenfrost shedding | Load-shed tests |
| Rust/Python PRNG drift | Divergent `p_c` estimates | Different RNG algorithm | High | Shared SplitMix64 across both planes | CI parity gate |
| Missing Rust worker | Slower Monte-Carlo run | Release crate unbuilt | Low | Automatic Python fallback | Fallback test |

---

## 6. Exit Codes & Integration

| Exit Code | Meaning | Action |
| :--- | :--- | :--- |
| `0` | Simulation, diagnosis, adaptation, or shedding calculation completed | Consume JSON receipt |
| `1` | Invalid graph state or modeling error | Inspect error JSON |
| `2` | Invalid CLI flag or unreadable input | Run `percolate-sre --help` |

---

## 7. Related Documentation

- [README](../README.md) — overview, quickstart, CLI/SDK/MCP, and competitive matrix
- [Specification](../spec.md) — formal contract
- [Architecture & Rationale](ARCHITECTURE_AND_RATIONALE.md) — deep internals
- [Usage & Examples](USAGE_AND_EXAMPLES.md) — recipes
- [Competitive Research](COMPETITIVE_RESEARCH.md) — comparison vs Sloth, Pyrra, OpenSLO, and Chaos Mesh

## 8. Operational Constraints

- Pure offline analytical engine: does **not** inject live Kubernetes faults (use `kintsugi-chaos` for controlled fault injection).
- Does **not** ingest live OTLP telemetry or act as an inline proxy (use `otel-breaker` for runtime circuit-breaking).
- Dual-licensed: Apache-2.0 (`LICENSE`, `NOTICE`) + Commercial (`LICENSE-COMMERCIAL.md`).

## 9. Verification Summary

- Run `pytest -W error` and `mypy src/percolate_sre` to verify all four physics-inspired SRE modules.
- Confirm SplitMix64 parity across Rust worker and pure-Python fallback.
- Use `percolate-sre --help` to inspect all CLI subcommands and JSON flags.
- All physics-inspired SRE modules run offline with zero external telemetry collectors.
- Refer to `docs/USAGE_AND_EXAMPLES.md` for CLI and SDK recipes.

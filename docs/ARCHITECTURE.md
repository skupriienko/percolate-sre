# percolate-sre — Architecture

## Overview

Distributed outages fail in nonlinear phase transitions: one overloaded dependency triggers retry storms, alert floods, and cascading collapse before static thresholds fire. `percolate-sre` predicts cascade thresholds, isolates Patient Zero, suppresses log chatter, and computes equilibrium load-shedding quotas in zero-dependency Python and Pure Safe Rust.

`percolate-sre` is structured as a deterministic, local-first package exposing a clean Python API, command-line interface, and optional stdio JSON-RPC 2.0 MCP server. All core transformations operate on explicit JSON/typed inputs without hidden network calls or implicit background daemons.

## High-Level Pipeline

```text
+-------------------+     +---------------------+     +----------------------+
| CLI / MCP / API   | --> | Input Validation &  | --> | Core Deterministic   |
| (JSON / typed)    |     | Normalization Layer |     | Engine / Algorithms  |
+-------------------+     +---------------------+     +----------------------+
                                                                 |
                                                                 v
+-------------------+     +---------------------+     +----------------------+
| Verified Receipt  | <-- | Structured Output   | <-- | Parity / Fallback    |
| & Exit Status     |     | (JSON / Markdown)   |     | (Rust or Pure Py)    |
+-------------------+     +---------------------+     +----------------------+
```

## Module Layout

| Layer | Responsibility | Key Invariant |
| :--- | :--- | :--- |
| Input / Models | Parse and validate caller payloads | Reject malformed schemas before execution |
| Core Engine | Deterministic scoring, analysis, or transformation | Same input always yields identical output |
| Parity / Native | Optional accelerated backend with pure-Python fallback | Identical semantics with or without native build |
| CLI Adapter | Human- and script-friendly subcommands | Stable exit codes and machine-readable JSON |
| MCP Server | Stdio JSON-RPC 2.0 tool exposure | Bounded line framing; no stdout log pollution |
| Tests & Examples | Unit/contract tests and runnable quickstart | Verified locally via `pytest -q` |

## Safety & Determinism Invariants

1. **No Hidden Side Effects**: Read/analysis commands do not mutate user files outside explicit output paths.
2. **Bounded Resource Use**: Input sizes and stdio framing are validated before expensive processing.
3. **Graceful Fallback**: Optional native extensions degrade cleanly to exact-parity pure Python.
4. **Reproducible Outputs**: Outputs avoid volatile timestamps or random seeds unless explicitly requested.
5. **Clear Scope Boundaries**: Non-goals and operational limits are documented under `When NOT to Use`.

## AIAG-VDA FMEA (Failure Mode and Effects Analysis)

| ID | Failure Mode | Effect | S | O | D | RPN | Mitigation |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| F1 | Malformed or missing input schema | Runtime exception or invalid result | 6 | 3 | 2 | 36 | Validate types and required fields at entry boundary |
| F2 | Optional native core unavailable | Acceleration path skipped | 3 | 4 | 1 | 12 | Automatic fallback to exact-parity pure Python |
| F3 | Oversized payload on CLI/MCP stdio | High memory usage or slow processing | 6 | 2 | 2 | 24 | Enforce bounded payload/line framing |
| F4 | Empty or boundary input set | Division by zero or empty index error | 5 | 3 | 2 | 30 | Explicit empty-input guards with safe default reports |
| F5 | Misinterpreted deterministic heuristic | Over-reliance outside tool scope | 4 | 3 | 2 | 24 | Document explicit non-goals in `README.md` |
| F6 | Downstream parser mismatch | Automation pipeline breaks | 5 | 2 | 2 | 20 | Stable JSON schema keys and unit-tested contracts |

## Deployment & Operational Model

- **Local Development**: `pip install -e . --no-build-isolation --no-deps`
- **CI / Headless Automation**: Invoke CLI with JSON arguments and check exit code.
- **Agent / MCP Integration**: Configure stdio server command (`percolate-sre-mcp` where provided) in MCP client config.
- **Observability**: Deterministic structured JSON output enables diffing and regression tracking in CI.

## Verification Checklist

- Run `pytest -q` to verify core invariants and edge cases.
- Run `examples/quickstart.py` (when present) to validate end-to-end API ergonomics.
- Run `docs/spec.md` cross-checks (when present) for full domain specification alignment.
- Verify no credentials, absolute local paths, or private data are embedded in outputs.

## References

- Repository README: `README.md`
- Competitive Analysis: `docs/COMPETITIVE_RESEARCH.md`
- Domain Specification: `docs/spec.md` (where present)

## Preserved Prior Notes

# percolate-sre — Architecture

## Overview

Distributed outages fail in nonlinear phase transitions: one overloaded dependency triggers retry storms, alert floods, and cascading collapse before static thresholds fire. `percolate-sre` predicts cascade thresholds, isolates Patient Zero, suppresses log chatter, and computes equilibrium load-shedding quotas in zero-dependency Python and Pure Safe Rust.

`percolate-sre` is structured as a deterministic, local-first package exposing a clean Python API, command-line interface, and optional stdio JSON-RPC 2.0 MCP server. All core transformations operate on explicit JSON/typed inputs without hidden network calls or implicit background daemons.

## High-Level Pipeline

```text
+-------------------+     +---------------------+     +----------------------+
| CLI / MCP / API   | --> | Input Validation &  | --> | Core Deterministic   |
| (JSON / typed)    |     | Normalization Layer |     | Engine / Algorithms  |
+-------------------+     +---------------------+     +----------------------+
                                                                 |
                                                                 v
+-------------------+     +---------------------+     +----------------------+
| Verified Receipt  | <-- | Structured Output   | <-- | Parity / Fallback    |
| & Exit Status     |     | (JSON / Markdown)   |     | (Rust or Pure Py)    |
+-------------------+     +---------------------+     +----------------------+
```

## Module Layout

| Layer | Responsibility | Key Invariant |
| :--- | :--- | :--- |
| Input / Models | Parse and validate caller payloads | Reject malformed schemas before execution |
| Core Engine | Deterministic scoring, analysis, or transformation | Same input always yields identical output |
| Parity / Native | Optional accelerated backend with pure-Python fallback | Identical semantics with or without native build |
| CLI Adapter | Human- and script-friendly subcommands | Stable exit codes and machine-readable JSON |
| MCP Server | Stdio JSON-RPC 2.0 tool exposure | Bounded line framing; no stdout log pollution |
| Tests & Examples | Unit/contract tests and runnable quickstart | Verified locally via `pytest -q` |

## Safety & Determinism Invariants

1. **No Hidden Side Effects**: Read/analysis commands do not mutate user files outside explicit output paths.
2. **Bounded Resource Use**: Input sizes and stdio framing are validated before expensive processing.
3. **Graceful Fallback**: Optional native extensions degrade cleanly to exact-parity pure Python.
4. **Reproducible Outputs**: Outputs avoid volatile timestamps or random seeds unless explicitly requested.
5. **Clear Scope Boundaries**: Non-goals and operational limits are documented under `When NOT to Use`.

## AIAG-VDA FMEA (Failure Mode and Effects Analysis)

| ID | Failure Mode | Effect | S | O | D | RPN | Mitigation |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| F1 | Malformed or missing input schema | Runtime exception or invalid result | 6 | 3 | 2 | 36 | Validate types and required fields at entry boundary |
| F2 | Optional native core unavailable | Acceleration path skipped | 3 | 4 | 1 | 12 | Automatic fallback to exact-parity pure Python |
| F3 | Oversized payload on CLI/MCP stdio | High memory usage or slow processing | 6 | 2 | 2 | 24 | Enforce bounded payload/line framing |
| F4 | Empty or boundary input set | Division by zero or empty index error | 5 | 3 | 2 | 30 | Explicit empty-input guards with safe default reports |
| F5 | Misinterpreted deterministic heuristic | Over-reliance outside tool scope | 4 | 3 | 2 | 24 | Document explicit non-goals in `README.md` |
| F6 | Downstream parser mismatch | Automation pipeline breaks | 5 | 2 | 2 | 20 | Stable JSON schema keys and unit-tested contracts |

## Deployment & Operational Model

- **Local Development**: `pip install -e . --no-build-isolation --no-deps`
- **CI / Headless Automation**: Invoke CLI with JSON arguments and check exit code.
- **Agent / MCP Integration**: Configure stdio server command (`percolate-sre-mcp` where provided) in MCP client config.
- **Observability**: Deterministic structured JSON output enables diffing and regression tracking in CI.

## Verification Checklist

- Run `pytest -q` to verify core invariants and edge cases.
- Run `examples/quickstart.py` (when present) to validate end-to-end API ergonomics.
- Run `docs/spec.md` cross-checks (when present) for full domain specification alignment.
- Verify no credentials, absolute local paths, or private data are embedded in outputs.

## References

- Repository README: `README.md`
- Competitive Analysis: `docs/COMPETITIVE_RESEARCH.md`
- Domain Specification: `docs/spec.md` (where present)

## Preserved Prior Notes

# Architecture — `percolate-sre`

`percolate-sre` predicts distributed cascade thresholds, isolates Patient Zero, suppresses alert chatter, and computes equilibrium load-shedding quotas in zero-dependency Python and Pure Safe Rust (`#![forbid(unsafe_code)]`).

## Dual-Plane Pipeline

```text
Service Dependency DAG + Metric Slice
  -> SplitMix64 Bond/Site Percolation (p_c, giant component, blast radius)
  -> Reverse SIR Patient Zero + Occam Minimum Hitting Set
  -> Weber-Fechner Alert Adaptation + Pulsar Derivative Detector
  -> Le Chatelier Backpressure Load-Shedding + Leidenfrost Retry Cut
```

## AIAG-VDA FMEA Summary

| Failure Mode | Effect | Severity | Mitigation |
| :--- | :--- | :---: | :--- |
| Cascade past critical `p_c` | Total outage | High | Monte-Carlo percolation threshold prediction |
| Alert flood (50+ firing alerts) | Slow root-cause triage | High | Reverse SIR + Occam minimal fault set |
| Retry storm thrashing | Latency collapse | High | Le Chatelier shedding + Leidenfrost cutoff |

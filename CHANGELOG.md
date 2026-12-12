# Changelog

All notable changes to `percolate-sre` are documented in this file.

## [1.0.1] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.0.0] - 2026-12-09

### Added
- Pure Safe Rust core (`rust/src/lib.rs`, `percolate-sre-worker --worker`) with `#![forbid(unsafe_code)]` and hex-framed single-line stdin/stdout IPC.
- 1:1 bit-identical Python fallback (`src/percolate_sre/rust_core/fallback.py`) implementing deterministic SplitMix64 Monte-Carlo bond/site percolation on service dependency DAGs (`p_c`, `survival_ratio`, `blast_probability`).
- Reverse SIR / causal DAG `patient_zero` root-cause ranker and Occam's Razor minimum-hitting-set parsimonious fault solver.
- Weber-Fechner neural-adaptation log-chatter suppressor and Pulsar derivative spike detector.
- Le Chatelier & Leidenfrost equilibrium load-shedding / backpressure quota calculator.
- CLI (`percolate-sre`: `percolate`, `diagnose`, `adapt`, `shed`, `mcp`) and 6-tool Stdio JSON-RPC 2.0 MCP server (`percolate-sre-mcp`, `MAX_MCP_CHARS=8000`).
- 5-tier test suite (unit, integration, property, fuzz, mutation guards) and 3 runnable examples.

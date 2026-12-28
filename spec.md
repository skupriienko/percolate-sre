# `percolate-sre` Specification (`v1.0.0`)

## 1. Overview & Module Composition

`percolate-sre` is a zero-dependency Python + Pure Safe Rust (`#![forbid(unsafe_code)]`) SRE reliability engine composing 7 core primitives:

| ID | Primitive | Role in `percolate-sre` |
| :--- | :--- | :--- |
| `#41` | **Percolator** | Deterministic SplitMix64 Monte-Carlo bond/site percolation on service dependency DAGs (`p_c`, `survival_ratio`, `blast_probability`). |
| `#110` | **Patient Zero** | Reverse SIR causal DAG root-cause ranker with timestamp consistency scoring. |
| `#60` | **Occam's Razor** | Minimum-hitting-set parsimonious fault solver over downstream causal reachability. |
| `#46` | **Adapter** | Weber-Fechner neural-adaptation log-chatter suppressor (`S = k * ln(1 + delta / baseline)`). |
| `#116` | **Pulsar** | First/second-derivative (`dx/dt`, `d2x/dt2`) z-score spike detector. |
| `#59` | **Le Chatelier** | Equilibrium backpressure and tiered load-shedding quota calculator (`critical`, `standard`, `best_effort`). |
| `#123` | **Leidenfrost** | Thermal-cushioning retry-storm boundary detector (`latency_ms / baseline_latency_ms >= leidenfrost_ratio`) cutting off non-critical retries. |

---

## 2. Pure Safe Rust Core & Hex-Framed IPC Contract

- **Crate:** `rust/Cargo.toml` (`percolate-sre-worker`, edition `2021`, zero external dependencies).
- **Safety:** `#![forbid(unsafe_code)]` in `rust/src/lib.rs` and `rust/src/main.rs`. Zero FFI (`extern "C"`, `cdylib`, `ctypes`, `pyo3` forbidden).
- **Wire Protocol:** `percolate-sre-worker --worker` reads one lowercase hex-encoded UTF-8 frame per line from `stdin` and writes one lowercase hex-encoded UTF-8 frame per line to `stdout`:
  - Request: `simulate\t<bond|site>\t<n_nodes>\t<p_fail_f64_hex_bits>\t<seed_u64>\t<trials_usize>\t<u:v:w_hex_bits,...>`
  - Response: `ok\t<p_c_hex>\t<survival_ratio_hex>\t<blast_probability_hex>\t<mean_lcc_size_hex>` (or `err\t<message>`).
- **1:1 Parity:** `src/percolate_sre/rust_core/fallback.py` implements the exact same SplitMix64 PRNG (`0x9E3779B97F4A7C15`, `0xBF58476D1CE4E5B9`, `0x94D049BB133111EB`), Union-Find LCC, and 19-point `p_c` sweep (`0.05..0.95`), guaranteeing bit-identical `f64` outputs between Rust and Python.

---

## 3. CLI & 6-Tool MCP Contract

### 3.1 CLI (`percolate-sre`)
- `percolate-sre percolate --graph <path> [--p-fail 0.2] [--mode bond|site] [--seed 42] [--trials 200]`
- `percolate-sre diagnose --graph <path> --symptoms s1,s2 [--max-faults 4]`
- `percolate-sre adapt --series x1,x2,... [--baseline 1.0] [--k-weber 0.15] [--jnd-threshold 0.05] [--z-threshold 2.5]`
- `percolate-sre shed --load <rps> --capacity <rps> --latency-ms <ms> [--baseline-latency-ms 20.0] [--leidenfrost-ratio 3.0]`
- `percolate-sre mcp`

### 3.2 Stdio JSON-RPC 2.0 MCP Server (`percolate-sre-mcp`)
- Enforces `MAX_MCP_CHARS = 8000` on all tool responses.
- Exposes 6 tools:
  1. `percolate_simulate`
  2. `percolate_patient_zero`
  3. `percolate_occam_solve`
  4. `percolate_adapt_alerts`
  5. `percolate_shed_load`
  6. `percolate_report`

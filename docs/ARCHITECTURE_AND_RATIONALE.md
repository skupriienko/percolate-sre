# Architecture and Rationale

## Design Goals

1. **Zero Runtime Dependencies**: Both the Python package (`dependencies = []`) and the Rust worker (`[dependencies]` empty) run in air-gapped or minimal container environments without third-party wheels or crates.
2. **Bit-Identical Determinism**: Monte-Carlo percolation uses SplitMix64 with IEEE-754 64-bit big-endian bit-packing (`struct.pack(">d", ...)` / `f64::from_bits`) over a hex-framed stdio pipe. Results are 100% reproducible across Rust and Python.
3. **Pure Safe Rust Isolation**: The worker runs as a child process (`percolate-sre-worker --worker`) with `#![forbid(unsafe_code)]`, avoiding FFI/ABI coupling (`ctypes`, `pyo3`, `cdylib`) and automatically falling back to Python when the binary is absent or `PERCOLATE_DISABLE_RUST=1` is set.

## Module Map

- `src/percolate_sre/rust_core/`: Hex-framed worker client (`worker.py`) and 1:1 Python fallback (`fallback.py`).
- `src/percolate_sre/percolator.py`: Graph normalization and SplitMix64 bond/site percolation (`#41`).
- `src/percolate_sre/diagnosis.py`: Reverse SIR Patient Zero ranker (`#110`) and Occam's Razor minimum-hitting-set solver (`#60`).
- `src/percolate_sre/adapter.py`: Weber-Fechner log-chatter suppressor (`#46`) and Pulsar derivative spike detector (`#116`).
- `src/percolate_sre/equilibrium.py`: Le Chatelier backpressure shedding (`#59`) and Leidenfrost retry-storm cutoff (`#123`).
- `src/percolate_sre/cli.py` & `src/percolate_sre/mcp_server.py`: CLI and 6-tool Stdio JSON-RPC 2.0 MCP server.

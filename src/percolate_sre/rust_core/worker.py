"""Leak-free hex-framed single-line stdio client for ``percolate-sre-worker --worker``."""
from __future__ import annotations

import atexit
import contextlib
import os
import shutil
import struct
import subprocess  # nosec B404
import sys
import threading
import weakref
from pathlib import Path

_BIN_NAME = "percolate-sre-worker"


def is_rust_disabled() -> bool:
    """Return True when the Rust worker is explicitly disabled via environment."""
    val = os.environ.get("PERCOLATE_DISABLE_RUST", "").strip().lower()
    return val in {"1", "true", "yes", "on"}


def find_worker_binary() -> Path | None:
    """Locate the compiled ``percolate-sre-worker`` binary if available."""
    if is_rust_disabled():
        return None
    exe = ".exe" if sys.platform == "win32" else ""
    bin_name = f"{_BIN_NAME}{exe}"
    here = Path(__file__).resolve()
    pkg_dir = here.parents[1]
    repo_root = here.parents[3] if len(here.parents) > 3 else pkg_dir.parent
    candidates = [
        pkg_dir / bin_name,
        repo_root / "rust" / "target" / "release" / bin_name,
        repo_root / "rust" / "target" / "debug" / bin_name,
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    found = shutil.which(bin_name)
    return Path(found) if found else None


def _terminate_proc_safely(proc: subprocess.Popen[str] | None, *, force_kill: bool = False) -> None:
    if proc is None:
        return
    for stream in (proc.stdin, proc.stdout):
        if stream is not None:
            with contextlib.suppress(BrokenPipeError, OSError):
                stream.close()
    if proc.poll() is None:
        try:
            if force_kill:
                proc.kill()
            else:
                proc.terminate()
            proc.wait(timeout=2.0)
        except (OSError, subprocess.SubprocessError):
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                proc.kill()
                proc.wait(timeout=1.0)
    else:
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            proc.wait(timeout=2.0)


def _terminate_proc_box(proc_box: list[subprocess.Popen[str] | None]) -> None:
    proc = proc_box[0]
    proc_box[0] = None
    _terminate_proc_safely(proc)


def _f64_to_hex_bits(val: float) -> str:
    return struct.pack(">d", float(val)).hex()


def _f64_from_hex_bits(hex_str: str) -> float:
    return float(struct.unpack(">d", bytes.fromhex(hex_str))[0])


class _RustWorkerClient:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc_box: list[subprocess.Popen[str] | None] = [None]
        self._bin_path: Path | None = None
        self._finalizer = weakref.finalize(self, _terminate_proc_box, self._proc_box)

    @property
    def _proc(self) -> subprocess.Popen[str] | None:
        return self._proc_box[0]

    @_proc.setter
    def _proc(self, value: subprocess.Popen[str] | None) -> None:
        self._proc_box[0] = value

    def close(self) -> None:
        with self._lock:
            _terminate_proc_box(self._proc_box)
            self._bin_path = None

    def _ensure_proc(self) -> subprocess.Popen[str] | None:
        binary = find_worker_binary()
        if binary is None:
            if self._proc is not None:
                _terminate_proc_box(self._proc_box)
            self._bin_path = None
            return None
        if self._proc is not None:
            if self._proc.poll() is None and self._bin_path == binary:
                return self._proc
            _terminate_proc_box(self._proc_box)
        try:
            proc = subprocess.Popen(  # nosec B603
                [str(binary), "--worker"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
            )
        except OSError:
            self._proc = None
            self._bin_path = None
            return None
        self._proc = proc
        self._bin_path = binary
        return proc

    def simulate(
        self,
        n_nodes: int,
        edges: list[tuple[int, int, float]],
        p_fail: float,
        site_mode: bool,
        seed: int,
        trials: int,
    ) -> dict[str, float] | None:
        if is_rust_disabled():
            return None
        mode_str = "site" if site_mode else "bond"
        edges_str = ",".join(
            f"{u}:{v}:{_f64_to_hex_bits(w)}" for u, v, w in edges
        )
        frame = (
            f"simulate\t{mode_str}\t{n_nodes}\t{_f64_to_hex_bits(p_fail)}"
            f"\t{seed & 0xFFFFFFFFFFFFFFFF}\t{trials}\t{edges_str}"
        )
        hex_in = frame.encode("utf-8").hex()

        with self._lock:
            proc = self._ensure_proc()
            if proc is None or proc.stdin is None or proc.stdout is None:
                return None
            try:
                proc.stdin.write(hex_in + "\n")
                proc.stdin.flush()
                reply_hex = proc.stdout.readline().strip()
                if not reply_hex:
                    _terminate_proc_box(self._proc_box)
                    return None
                reply = bytes.fromhex(reply_hex).decode("utf-8")
                parts = reply.split("\t")
                if len(parts) != 5 or parts[0] != "ok":
                    return None
                return {
                    "p_c": _f64_from_hex_bits(parts[1]),
                    "survival_ratio": _f64_from_hex_bits(parts[2]),
                    "blast_probability": _f64_from_hex_bits(parts[3]),
                    "mean_lcc_size": _f64_from_hex_bits(parts[4]),
                }
            except (OSError, ValueError, struct.error, UnicodeDecodeError):
                _terminate_proc_box(self._proc_box)
                return None


_WORKER_CLIENT = _RustWorkerClient()
atexit.register(_WORKER_CLIENT.close)


def call_rust_percolate(
    n_nodes: int,
    edges: list[tuple[int, int, float]],
    p_fail: float,
    site_mode: bool,
    seed: int,
    trials: int,
) -> dict[str, float] | None:
    """Invoke the Pure Safe Rust worker, returning None if unavailable."""
    return _WORKER_CLIENT.simulate(n_nodes, edges, p_fail, site_mode, seed, trials)


def close_worker() -> None:
    """Close the cached Rust worker subprocess if running."""
    _WORKER_CLIENT.close()

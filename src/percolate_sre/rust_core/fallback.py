"""1:1 Pure Python fallback for the SplitMix64 Monte-Carlo percolation simulator."""

from __future__ import annotations

_MASK64 = 0xFFFFFFFFFFFFFFFF
_INV_2_53 = 1.0 / float(1 << 53)


class SplitMix64:
    """Deterministic 64-bit SplitMix64 PRNG matching Rust's wrapping arithmetic."""

    def __init__(self, seed: int) -> None:
        self._state = seed & _MASK64

    def next_u64(self) -> int:
        self._state = (self._state + 0x9E3779B97F4A7C15) & _MASK64
        z = self._state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK64
        return (z ^ (z >> 31)) & _MASK64

    def next_f64(self) -> float:
        return float(self.next_u64() >> 11) * _INV_2_53


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n
        self.alive = [True] * n

    def find(self, x: int) -> int:
        parent = self.parent
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]

    def max_component(self) -> int:
        best = 0
        for i, p in enumerate(self.parent):
            if self.alive[i] and p == i and self.size[i] > best:
                best = self.size[i]
        return best


def _clamp01(x: float) -> float:
    if x < 0.0:
        return 0.0
    if x > 1.0:
        return 1.0
    return x


def _run_monte_carlo(
    n_nodes: int,
    edges: list[tuple[int, int, float]],
    p_fail: float,
    site_mode: bool,
    seed: int,
    trials: int,
) -> tuple[float, float, float]:
    if n_nodes <= 0 or trials <= 0:
        return (0.0, 0.0, 0.0)
    p_clamped = _clamp01(p_fail)
    rng = SplitMix64(seed)
    total_lcc = 0.0
    blast_count = 0
    half_n = 0.5 * float(n_nodes)

    for _ in range(trials):
        uf = _UnionFind(n_nodes)
        if site_mode:
            for i in range(n_nodes):
                r = rng.next_f64()
                if r < p_clamped:
                    uf.alive[i] = False
                    uf.size[i] = 0
            for u, v, w in edges:
                if (
                    0 <= u < n_nodes
                    and 0 <= v < n_nodes
                    and uf.alive[u]
                    and uf.alive[v]
                    and w > 0.0
                ):
                    uf.union(u, v)
        else:
            for u, v, w in edges:
                if 0 <= u < n_nodes and 0 <= v < n_nodes:
                    eff_p = _clamp01(p_clamped * _clamp01(w))
                    r = rng.next_f64()
                    if r >= eff_p:
                        uf.union(u, v)
        max_cc = uf.max_component()
        total_lcc += float(max_cc)
        if float(max_cc) < half_n:
            blast_count += 1

    mean_lcc = total_lcc / float(trials)
    survival_ratio = mean_lcc / float(n_nodes)
    blast_probability = float(blast_count) / float(trials)
    return (survival_ratio, blast_probability, mean_lcc)


def simulate_percolation_py(
    n_nodes: int,
    edges: list[tuple[int, int, float]],
    p_fail: float,
    site_mode: bool,
    seed: int,
    trials: int,
) -> dict[str, float]:
    """Run deterministic SplitMix64 Monte-Carlo percolation in Pure Python."""
    if n_nodes <= 0 or trials <= 0:
        return {
            "p_c": 0.0,
            "survival_ratio": 0.0,
            "blast_probability": 0.0,
            "mean_lcc_size": 0.0,
        }

    survival_ratio, blast_probability, mean_lcc_size = _run_monte_carlo(
        n_nodes, edges, p_fail, site_mode, seed, trials
    )

    sweep_seed = (seed ^ 0x9E3779B97F4A7C15) & _MASK64
    sweep_trials = max(16, min(trials, 64))
    p_c = 1.0
    for k in range(1, 20):
        p_grid = float(k) * 0.05
        sr, _, _ = _run_monte_carlo(n_nodes, edges, p_grid, site_mode, sweep_seed, sweep_trials)
        if sr < 0.5:
            p_c = p_grid
            break

    return {
        "p_c": p_c,
        "survival_ratio": survival_ratio,
        "blast_probability": blast_probability,
        "mean_lcc_size": mean_lcc_size,
    }

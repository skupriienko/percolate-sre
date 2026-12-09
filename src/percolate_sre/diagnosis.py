"""#110 Patient Zero (Reverse SIR causal DAG) and #60 Occam's Razor minimum-hitting-set solver."""
from __future__ import annotations

import math
from collections import deque
from collections.abc import Mapping, Sequence
from itertools import combinations

from .models import OccamSolution, PatientZeroCandidate


def _build_adj(
    nodes: Sequence[str],
    edges: Sequence[tuple[str, str] | tuple[str, str, float]],
) -> tuple[list[str], dict[str, list[str]]]:
    adj: dict[str, list[str]] = {}
    ordered: list[str] = []
    for n in nodes:
        if n not in adj:
            adj[n] = []
            ordered.append(n)
    for edge in edges:
        src, dst = edge[0], edge[1]
        if src not in adj:
            adj[src] = []
            ordered.append(src)
        if dst not in adj:
            adj[dst] = []
            ordered.append(dst)
        if dst not in adj[src]:
            adj[src].append(dst)
    return ordered, adj


def _bfs_distances(start: str, adj: Mapping[str, Sequence[str]]) -> dict[str, int]:
    dist: dict[str, int] = {start: 0}
    queue: deque[str] = deque([start])
    while queue:
        cur = queue.popleft()
        cur_d = dist[cur]
        for nxt in adj.get(cur, ()):
            if nxt not in dist:
                dist[nxt] = cur_d + 1
                queue.append(nxt)
    return dist


def rank_patient_zero(
    nodes: Sequence[str],
    edges: Sequence[tuple[str, str] | tuple[str, str, float]],
    observed_symptoms: Sequence[str],
    *,
    timestamps: Mapping[str, float] | None = None,
) -> list[PatientZeroCandidate]:
    """Rank root-cause candidates via Reverse SIR causal DAG reachability."""
    ordered, adj = _build_adj(nodes, edges)
    symptom_set = {s for s in observed_symptoms if s in adj}
    if not ordered or not symptom_set:
        return []

    n_total = max(len(ordered), 1)
    in_degree: dict[str, int] = {n: 0 for n in ordered}
    for src, dsts in adj.items():
        for dst in dsts:
            if dst in in_degree and dst != src:
                in_degree[dst] += 1

    min_ts = (
        min(float(timestamps[n]) for n in ordered if n in timestamps)
        if timestamps
        else 0.0
    )

    candidates: list[PatientZeroCandidate] = []
    for node in ordered:
        dists = _bfs_distances(node, adj)
        reached = sorted(s for s in symptom_set if s in dists)
        if not reached:
            continue

        coverage = float(len(reached)) / float(len(symptom_set))
        mean_dist = sum(float(dists[s]) for s in reached) / float(len(reached))
        amplification = float(len(dists)) / float(n_total)
        root_prior = 1.0 / (1.0 + float(in_degree[node]))

        ts_factor = 1.0
        ts_earliness = root_prior
        if timestamps is not None and node in timestamps:
            t_u = float(timestamps[node])
            later_violations = sum(
                1 for s in reached if s in timestamps and float(timestamps[s]) < t_u
            )
            ts_factor = 1.0 / (1.0 + float(later_violations))
            ts_earliness = 1.0 / (1.0 + max(0.0, t_u - min_ts))

        score = (0.50 * coverage + 0.30 * amplification + 0.20 * ts_earliness) * ts_factor
        candidates.append(
            PatientZeroCandidate(
                node=node,
                score=round(score, 6),
                coverage=round(coverage, 6),
                reachable_symptoms=tuple(reached),
                mean_causal_distance=round(mean_dist, 6),
                amplification=round(amplification, 6),
            )
        )

    candidates.sort(key=lambda c: (-c.coverage, -c.score, -c.amplification, c.node))
    return candidates


def solve_occam_faults(
    nodes: Sequence[str],
    edges: Sequence[tuple[str, str] | tuple[str, str, float]],
    observed_symptoms: Sequence[str],
    *,
    max_faults: int = 4,
) -> OccamSolution:
    """Find parsimonious minimum-hitting-set fault explanations covering observed symptoms."""
    ordered, adj = _build_adj(nodes, edges)
    symptom_set = {s for s in observed_symptoms if s in adj}
    if not symptom_set:
        return OccamSolution(
            fault_sets=(),
            min_fault_count=0,
            covered_symptoms=(),
            uncovered_symptoms=(),
            parsimony_score=1.0,
        )

    cover_map: dict[str, set[str]] = {}
    for node in ordered:
        dists = _bfs_distances(node, adj)
        covered = set(dists.keys()) & symptom_set
        if covered:
            cover_map[node] = covered

    # Keep only non-empty candidates sorted by descending coverage, then name
    candidates = sorted(cover_map.keys(), key=lambda n: (-len(cover_map[n]), n))
    cap_k = max(1, min(int(max_faults), len(symptom_set), len(candidates)))

    found_sets: list[tuple[str, ...]] = []
    for k in range(1, cap_k + 1):
        # Guard combinatorial explosion: use exact search when C(n, k) <= 25000
        if math.comb(len(candidates), k) > 25000:
            break
        for combo in combinations(candidates, k):
            union_cov: set[str] = set()
            for c in combo:
                union_cov.update(cover_map[c])
            if union_cov == symptom_set:
                found_sets.append(tuple(sorted(combo)))
        if found_sets:
            break

    if not found_sets and candidates:
        # Greedy set-cover fallback
        remaining = set(symptom_set)
        chosen: list[str] = []
        while remaining and len(chosen) < cap_k:
            best_node = max(
                candidates,
                key=lambda n: (len(cover_map[n] & remaining), -ord(n[0]) if n else 0),
            )
            gain = cover_map[best_node] & remaining
            if not gain:
                break
            chosen.append(best_node)
            remaining -= gain
        if chosen:
            found_sets.append(tuple(sorted(chosen)))

    if not found_sets:
        return OccamSolution(
            fault_sets=(),
            min_fault_count=0,
            covered_symptoms=(),
            uncovered_symptoms=tuple(sorted(symptom_set)),
            parsimony_score=0.0,
        )

    covered_union: set[str] = set()
    for c in found_sets[0]:
        covered_union.update(cover_map[c])
    uncovered = sorted(symptom_set - covered_union)
    min_k = len(found_sets[0])
    parsimony = float(len(covered_union)) / float(max(min_k * len(symptom_set), 1))

    unique_sets = tuple(sorted(set(found_sets)))
    return OccamSolution(
        fault_sets=unique_sets,
        min_fault_count=min_k,
        covered_symptoms=tuple(sorted(covered_union)),
        uncovered_symptoms=tuple(uncovered),
        parsimony_score=round(min(1.0, parsimony), 6),
    )

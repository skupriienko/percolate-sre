"""#46 Weber-Fechner neural-adaptation chatter suppressor & #116 Pulsar spike detector."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .models import AdaptationResult, PulsarSpike


def adapt_alerts(
    series: Sequence[float],
    *,
    baseline: float = 1.0,
    k_weber: float = 0.15,
    jnd_threshold: float = 0.05,
    z_threshold: float = 2.5,
) -> AdaptationResult:
    """Suppress repetitive log chatter via Weber-Fechner adaptation and detect Pulsar spikes."""
    if not series:
        return AdaptationResult(
            total_events=0,
            emitted_count=0,
            suppressed_count=0,
            noise_reduction_ratio=0.0,
            emitted_indices=(),
            pulsar_spikes=(),
            final_baseline=float(baseline),
        )

    values = [float(x) for x in series]
    cur_base = max(float(baseline), 1e-9)
    emitted: list[int] = []
    suppressed = 0

    for idx, val in enumerate(values):
        delta = abs(val - cur_base)
        stimulus = float(k_weber) * math.log1p(delta / max(cur_base, 1e-9))
        if stimulus < float(jnd_threshold):
            suppressed += 1
            cur_base = max(1e-9, 0.85 * cur_base + 0.15 * val)
        else:
            emitted.append(idx)
            cur_base = max(1e-9, 0.95 * cur_base + 0.05 * val)

    # Pulsar derivative spike detector
    d1 = [values[i] - values[i - 1] for i in range(1, len(values))]
    spikes: list[PulsarSpike] = []
    if len(d1) >= 2:
        mean_d1 = sum(d1) / float(len(d1))
        var_d1 = sum((x - mean_d1) ** 2 for x in d1) / float(len(d1))
        std_d1 = math.sqrt(var_d1)
        if std_d1 > 1e-9:
            for j, dv in enumerate(d1):
                idx = j + 1
                d2 = dv - d1[j - 1] if j > 0 else 0.0
                z_score = abs(dv - mean_d1) / std_d1
                if z_score >= float(z_threshold):
                    spikes.append(
                        PulsarSpike(
                            index=idx,
                            value=values[idx],
                            first_derivative=round(dv, 6),
                            second_derivative=round(d2, 6),
                            z_score=round(z_score, 6),
                        )
                    )

    total = len(values)
    noise_reduction = float(suppressed) / float(total)
    return AdaptationResult(
        total_events=total,
        emitted_count=len(emitted),
        suppressed_count=suppressed,
        noise_reduction_ratio=round(noise_reduction, 6),
        emitted_indices=tuple(emitted),
        pulsar_spikes=tuple(spikes),
        final_baseline=round(cur_base, 6),
    )

"""Simülasyon belirsizliği. İki AYRI kaynak vardır ve ayrı alanlarda raporlanır:

(a) Monte Carlo gürültüsü (``mc_interval``): yaprak sayaçlarından çokterimli yeniden örnekleme;
    segment payları için %2,5 ve %97,5 persentil -> simulation.json ``segments[].p_lo / p_hi``.
    N büyüdükçe daralır.
(b) Çizge belirsizliği (``graph_perturbation``): her tekrarda kenar yarıçapları 0,85–1,15 katı
    arasında rastgele çarpanla bozulur ve uç dal budama eşiği (2 mm, 3 mm) denenir; tekrarlar arası
    persentiller -> simulation.json ``graph_perturbation``. Maske hatalarını ve ince dal eksiklerini
    yansıtır.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np

from src.sim.walk import Tree, WalkResult, simulate

PCT = (2.5, 97.5)


def mc_interval(
    result: WalkResult,
    tree: Tree,
    segment_ids: Sequence[int],
    rng: np.random.Generator,
    n_boot: int = 1000,
) -> dict[int, tuple[float, float]]:
    """(a) Monte Carlo aralığı: segment -> (p_lo, p_hi).

    Ulaşan hücre sayısı sabit tutularak yaprak sayaçları çokterimli dağılımdan ``n_boot`` kez
    yeniden örneklenir; her örnekte segment payları (ulaşan hücrelere göre) hesaplanır.
    """
    n = result.n_arrived
    if n == 0:
        return {s: (0.0, 0.0) for s in segment_ids}
    leaves = np.array(sorted(result.leaf_counts), dtype=np.int64)
    counts = np.array([result.leaf_counts[i] for i in leaves], dtype=float)
    draws = rng.multinomial(n, counts / counts.sum(), size=n_boot)  # (n_boot, yaprak)
    leaf_seg = tree.segment[leaves]
    out: dict[int, tuple[float, float]] = {}
    for s in segment_ids:
        share = draws[:, leaf_seg == s].sum(axis=1) / n
        lo, hi = np.percentile(share, PCT)
        out[s] = (float(lo), float(hi))
    return out


def graph_perturbation(
    graph: Mapping,
    k: int,
    segment_ids: Sequence[int],
    seed: int,
    *,
    runs: int = 200,
    n_cells: int = 20_000,
    radius_noise: Sequence[float] = (0.85, 1.15),
    prune_options: Sequence[float] = (2.0, 3.0),
    loss_lambda: float = 0.0,
) -> dict:
    """(b) Çizge belirsizliği: ``{"runs", "p_lo", "p_hi"}`` (listeler ``segment_ids`` sırasında).

    Tekrar r, budama eşiği olarak ``prune_options[r % len]`` kullanır; böylece eşikler eşit sayıda
    denenir. Tüm tekrarlar tek bir ``default_rng(seed)`` akışından beslenir (yeniden üretilebilir).
    """
    if runs < 1:
        raise ValueError("runs en az 1 olmalı")
    rng = np.random.default_rng(seed)
    shares = np.zeros((runs, len(segment_ids)))
    for r in range(runs):
        res = simulate(
            graph,
            k,
            n_cells,
            seed,
            prune_mm=prune_options[r % len(prune_options)],
            radius_noise=radius_noise,
            loss_lambda=loss_lambda,
            rng=rng,
            warn=False,
        )
        frac = res.segment_fractions()
        shares[r] = [frac.get(s, 0.0) for s in segment_ids]
    lo, hi = np.percentile(shares, PCT, axis=0)
    return {"runs": runs, "p_lo": lo.tolist(), "p_hi": hi.tolist()}

"""Karaciğer içi hücre yürüyüşü (simülasyon çekirdeği, Sprint 2 / v0).

Portal ven ağacı (graph.json) yönlü bir ağaçtır. Köke N hücre bırakılır; her dallanmada hücre,
çocuk dalın yarıçapının k. kuvvetiyle orantılı olasılıkla bir çocuk seçer:

    p(çocuk) = r_çocuk^k / Σ r^k        k = 2 (kesit alanı), k = 3 (Murray yasası)

Ana analizde hücre yaprağa varınca durur ve yaprağın segment sayacı artar. Hücre kaybı
(loss_lambda > 0) yalnızca uzantıdır: her kenarda hayatta kalma olasılığı exp(-λ·uzunluk).

Hücreler toplu (vektörleştirilmiş) yürütülür; döngü yalnızca ağaç derinliği kadardır.
Rastgelelik tek kaynaktan gelir: numpy.random.default_rng(seed).
"""

from __future__ import annotations

import warnings
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

UNASSIGNED_WARN = 0.05  # atanmamış yaprak oranı bunu aşarsa uyarı
LOST = -1  # kaybolan hücrelerin "segment" kodu (iç kullanım)


@dataclass
class Tree:
    """graph.json'dan hazırlanmış, simülasyona uygun dizi temsili.

    Düğümler 0..n-1 iç indeksleriyle tutulur; ``node_ids`` iç indeksten graph.json id'sine eşler.
    """

    node_ids: np.ndarray  # (n,) graph.json id'leri
    parent: np.ndarray  # (n,) ebeveyn iç indeksi; kök için -1
    radius: np.ndarray  # (n,) ebeveynden gelen kenarın yarıçapı (mm); kök için nan
    length: np.ndarray  # (n,) ebeveynden gelen kenarın uzunluğu (mm); kök için 0
    segment: np.ndarray  # (n,) yaprak segmenti 1–8; yoksa 0
    root: int
    children: list[list[int]] = field(default_factory=list)

    @property
    def n(self) -> int:
        return len(self.node_ids)

    def leaves(self) -> np.ndarray:
        return np.array([i for i in range(self.n) if not self.children[i]], dtype=np.int64)

    def depth(self) -> int:
        best, stack = 0, [(self.root, 0)]
        while stack:
            i, d = stack.pop()
            best = max(best, d)
            stack.extend((c, d + 1) for c in self.children[i])
        return best


def tree_from_graph(graph: Mapping) -> Tree:
    """graph.json sözlüğünden Tree üretir (şemaya uygun olduğu varsayılır)."""
    ids = [n["id"] for n in graph["nodes"]]
    index = {nid: i for i, nid in enumerate(ids)}
    n = len(ids)
    parent = np.full(n, -1, dtype=np.int64)
    radius = np.full(n, np.nan)
    length = np.zeros(n)
    segment = np.zeros(n, dtype=np.int64)
    children: list[list[int]] = [[] for _ in range(n)]
    for e in graph["edges"]:
        a, b = index[e["from"]], index[e["to"]]
        parent[b] = a
        radius[b] = float(e["radius_mm"])
        length[b] = float(e["length_mm"])
        children[a].append(b)
    for node in graph["nodes"]:
        if node["segment_id"] is not None:
            segment[index[node["id"]]] = int(node["segment_id"])
    return Tree(
        node_ids=np.asarray(ids, dtype=np.int64),
        parent=parent,
        radius=radius,
        length=length,
        segment=segment,
        root=index[graph["root_id"]],
        children=children,
    )


def prune(tree: Tree, prune_mm: float) -> Tree:
    """Uç dal budama: uzunluğu ``prune_mm``'den kısa olan uç kenarları (yaprağa giden) siler.

    Tek geçiştir (yinelenmez): iskeletleştirmenin ürettiği kısa sahte uçları temizler.
    Bütün çocukları silinen düğüm yaprak olur ve silinen yaprakların en sık segmentini alır
    (eşitlikte küçük id; hepsi atanmamışsa atanmamış). 0 = budama yok.
    """
    if prune_mm <= 0:
        return tree
    remove = np.zeros(tree.n, dtype=bool)
    for leaf in tree.leaves():
        if leaf != tree.root and tree.length[leaf] < prune_mm:
            remove[leaf] = True
    if not remove.any():
        return tree
    segment = tree.segment.copy()
    children = [[c for c in kids if not remove[c]] for kids in tree.children]
    for i in range(tree.n):
        if tree.children[i] and not children[i] and not remove[i]:
            segs = [int(tree.segment[c]) for c in tree.children[i] if tree.segment[c] > 0]
            segment[i] = min(set(segs), key=lambda s: (-segs.count(s), s)) if segs else 0
    keep = ~remove
    new_index = -np.ones(tree.n, dtype=np.int64)
    new_index[keep] = np.arange(int(keep.sum()))
    parent = np.where(tree.parent[keep] >= 0, new_index[np.maximum(tree.parent[keep], 0)], -1)
    return Tree(
        node_ids=tree.node_ids[keep],
        parent=parent,
        radius=tree.radius[keep],
        length=tree.length[keep],
        segment=segment[keep],
        root=int(new_index[tree.root]),
        children=[[int(new_index[c]) for c in children[i]] for i in np.flatnonzero(keep)],
    )


def perturb_radii(tree: Tree, noise: Sequence[float], rng: np.random.Generator) -> Tree:
    """Her kenarın yarıçapını [alt, üst] aralığından düzgün çekilen bir çarpanla değiştirir."""
    lo, hi = float(noise[0]), float(noise[1])
    factors = rng.uniform(lo, hi, size=tree.n)
    return Tree(
        node_ids=tree.node_ids,
        parent=tree.parent,
        radius=tree.radius * factors,
        length=tree.length,
        segment=tree.segment,
        root=tree.root,
        children=tree.children,
    )


def _branch_tables(tree: Tree, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Her düğüm için çocuk tablosu ve kümülatif seçim olasılığı (dolgu: -1 / 1.0)."""
    width = max((len(c) for c in tree.children), default=0) or 1
    kids = -np.ones((tree.n, width), dtype=np.int64)
    cum = np.ones((tree.n, width))
    for i, c in enumerate(tree.children):
        if not c:
            continue
        w = tree.radius[c] ** k
        kids[i, : len(c)] = c
        cum[i, : len(c)] = np.cumsum(w / w.sum())
        cum[i, len(c) - 1] = 1.0  # yuvarlama artığına karşı
    return kids, cum


@dataclass
class WalkResult:
    """Tek bir yürüyüşün ham sonucu."""

    leaf_counts: dict[int, int]  # iç yaprak indeksi -> varan hücre sayısı
    segment_counts: dict[int, int]  # segment 1–8 -> sayı (yalnızca varan hücreler)
    n_unassigned: int  # segmenti olmayan yaprağa varan hücre
    n_lost: int  # yolda kaybolan hücre (loss_lambda > 0 ise)
    n_cells: int
    paths: list[list[int]]  # ilk n_paths hücrenin graph.json id dizisi
    path_end_segments: list[int | None]

    @property
    def n_arrived(self) -> int:
        return self.n_cells - self.n_lost

    def segment_fractions(self) -> dict[int, float]:
        """Segment payları, ulaşan hücrelere göre (toplam + unassigned = 1)."""
        if self.n_arrived == 0:
            return {}
        return {s: c / self.n_arrived for s, c in sorted(self.segment_counts.items())}

    @property
    def unassigned_fraction(self) -> float:
        return self.n_unassigned / self.n_arrived if self.n_arrived else 0.0

    @property
    def lost_fraction(self) -> float:
        return self.n_lost / self.n_cells


def walk(
    tree: Tree,
    k: int,
    n_cells: int,
    rng: np.random.Generator,
    *,
    loss_lambda: float = 0.0,
    n_paths: int = 0,
    warn: bool = True,
) -> WalkResult:
    """Hazırlanmış ağaçta N hücreyi toplu yürütür."""
    if k not in (2, 3):
        raise ValueError("k yalnızca 2 (kesit alanı) veya 3 (Murray) olabilir")
    if n_cells < 1:
        raise ValueError("n_cells en az 1 olmalı")
    kids, cum = _branch_tables(tree, k)
    has_kids = kids[:, 0] >= 0
    cur = np.full(n_cells, tree.root, dtype=np.int64)
    alive = np.ones(n_cells, dtype=bool)
    n_paths = min(n_paths, n_cells)
    trace = [cur[:n_paths].copy()] if n_paths else []

    while True:
        moving = alive & has_kids[cur]
        if not moving.any():
            break
        idx = np.flatnonzero(moving)
        u = rng.random(idx.size)
        choice = (u[:, None] > cum[cur[idx]]).sum(axis=1)
        nxt = kids[cur[idx], choice]
        cur[idx] = nxt
        if loss_lambda > 0:
            survive = rng.random(idx.size) < np.exp(-loss_lambda * tree.length[nxt])
            alive[idx[~survive]] = False
        if n_paths:
            # bu adımda hareket etmeyen (yaprakta durmuş / kaybolmuş) hücreler için -1 dolgusu
            step = np.where(moving[:n_paths], cur[:n_paths], -1)
            trace.append(step)

    arrived = cur[alive]
    leaf_idx, leaf_cnt = np.unique(arrived, return_counts=True)
    leaf_counts = {int(i): int(c) for i, c in zip(leaf_idx, leaf_cnt, strict=True)}
    seg_counts: dict[int, int] = {}
    n_unassigned = 0
    for i, c in leaf_counts.items():
        s = int(tree.segment[i])
        if s == 0:
            n_unassigned += c
        else:
            seg_counts[s] = seg_counts.get(s, 0) + c

    paths: list[list[int]] = []
    ends: list[int | None] = []
    if n_paths:
        table = np.stack(trace, axis=1)
        for j in range(n_paths):
            row = table[j][table[j] >= 0]
            paths.append([int(tree.node_ids[i]) for i in row])
            seg = int(tree.segment[row[-1]])
            ends.append(seg if (alive[j] and seg > 0) else None)

    result = WalkResult(
        leaf_counts=leaf_counts,
        segment_counts=seg_counts,
        n_unassigned=n_unassigned,
        n_lost=int((~alive).sum()),
        n_cells=n_cells,
        paths=paths,
        path_end_segments=ends,
    )
    if warn and result.unassigned_fraction > UNASSIGNED_WARN:
        warnings.warn(
            f"Atanmamış yaprağa varan hücre oranı {result.unassigned_fraction:.3f} "
            f"(> {UNASSIGNED_WARN}); segment ataması kontrol edilmeli.",
            stacklevel=2,
        )
    return result


def simulate(
    graph: Mapping,
    k: int,
    n_cells: int,
    seed: int,
    *,
    prune_mm: float = 0.0,
    radius_noise: Sequence[float] | None = None,
    loss_lambda: float = 0.0,
    n_paths: int = 0,
    rng: np.random.Generator | None = None,
    warn: bool = True,
) -> WalkResult:
    """graph.json -> yürüyüş sonucu. Aynı girdi ve tohum aynı sonucu verir.

    ``radius_noise`` verilirse yarıçaplar tek seferlik rastgele çarpanla bozulur (çizge belirsizliği
    tekrarları için; ana koşuda None).
    """
    rng = np.random.default_rng(seed) if rng is None else rng
    tree = prune(tree_from_graph(graph), prune_mm)
    if radius_noise is not None:
        tree = perturb_radii(tree, radius_noise, rng)
    return walk(tree, k, n_cells, rng, loss_lambda=loss_lambda, n_paths=n_paths, warn=warn)

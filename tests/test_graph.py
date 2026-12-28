"""Çizge çıkarımı testleri: yapay Y biçimli boru (bilinen yarıçap ve dallanma).

Plandaki zorunlu kontroller:
  * beklenen düğüm sayısı
  * yarıçap hatası 1 vokselin altında
  * sonuç ağaçtır (döngüsüz, tek bileşenli, tek kök)
  * tüm kenar uzunlukları pozitif
Ek: çıktı gerçek `graph.schema.json` ve `tools/validate.py` anlamsal kurallarından geçer;
voksel aralığı mm yerine voksel sanılırsa test kırılır.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.graph.extract import (  # noqa: E402
    clean_mask,
    close_holes,
    extract_graph,
    largest_component,
    prune_short_leaves,
    radius_field,
    skeletonize_mask,
)
from tools.validate import validate_document  # noqa: E402

# Y borusu: gövde (yarıçap 4 mm) ikiye ayrılır (3 mm ve 2 mm).
TRUNK_R, LEFT_R, RIGHT_R = 4.0, 3.0, 2.0
SEGMENTS = (
    ((45, 30, 5), (45, 30, 32), TRUNK_R),
    ((45, 30, 32), (22, 30, 60), LEFT_R),
    ((45, 30, 32), (70, 30, 60), RIGHT_R),
)


def y_pipe(spacing: tuple[float, float, float], shape: tuple[int, int, int] = (90, 60, 70)):
    """Bilinen yarıçaplı üç silindirden Y biçimli ikili maske üretir."""
    grid = np.indices(shape, dtype=float)
    mm = np.stack([grid[i] * spacing[i] for i in range(3)], axis=0)
    mask = np.zeros(shape, dtype=bool)
    for start, end, radius in SEGMENTS:
        a = np.array([start[i] * spacing[i] for i in range(3)])
        b = np.array([end[i] * spacing[i] for i in range(3)])
        ab = b - a
        projection = ((mm - a[:, None, None, None]) * ab[:, None, None, None]).sum(0) / (ab @ ab)
        t = np.clip(projection, 0, 1)
        closest = a[:, None, None, None] + t * ab[:, None, None, None]
        mask |= np.sqrt(((mm - closest) ** 2).sum(0)) <= radius
    return mask


def build(spacing):
    mask = y_pipe(spacing)
    affine = np.diag([*spacing, 1.0])
    return extract_graph(
        mask,
        spacing,
        affine,
        case_id="TOY-001",
        dataset="TOY",
        mask_version="yapay-y-boru",
        created_at="2026-12-28T00:00:00Z",
    )


SPACINGS = [(1.0, 1.0, 1.0), (0.8, 0.8, 1.5)]


@pytest.mark.parametrize("spacing", SPACINGS)
def test_dugum_ve_kenar_sayisi(spacing):
    """Y borusunda 1 kök + 1 dallanma + 2 yaprak = 4 düğüm, 3 kenar beklenir."""
    graph, notes = build(spacing)
    assert len(graph["nodes"]) == 4, notes
    assert len(graph["edges"]) == 3
    types = sorted(n["type"] for n in graph["nodes"])
    assert types == ["branch", "leaf", "leaf", "root"]


@pytest.mark.parametrize("spacing", SPACINGS)
def test_yaricap_hatasi_bir_vokselin_altinda(spacing):
    """Ölçülen yarıçaplar gerçek değerlerden en çok bir voksel kadar sapar."""
    graph, _ = build(spacing)
    tolerance = max(spacing)
    measured = sorted(e["radius_mm"] for e in graph["edges"])
    for found, expected in zip(measured, sorted([TRUNK_R, LEFT_R, RIGHT_R]), strict=True):
        assert abs(found - expected) < tolerance, (found, expected, tolerance)


@pytest.mark.parametrize("spacing", SPACINGS)
def test_cikti_agactir(spacing):
    """Tek kök, tek ebeveyn, döngü yok, kökten her düğüme erişilir."""
    graph, _ = build(spacing)
    roots = [n["id"] for n in graph["nodes"] if n["type"] == "root"]
    assert roots == [graph["root_id"]]
    parents = [e["to"] for e in graph["edges"]]
    assert len(parents) == len(set(parents)), "bir düğümün iki ebeveyni var"
    children: dict[int, list[int]] = {n["id"]: [] for n in graph["nodes"]}
    for edge in graph["edges"]:
        children[edge["from"]].append(edge["to"])
    seen, stack = set(), [graph["root_id"]]
    while stack:
        node = stack.pop()
        assert node not in seen, "döngü var"
        seen.add(node)
        stack.extend(children[node])
    assert len(seen) == len(graph["nodes"]), "çizge tek parça değil"


@pytest.mark.parametrize("spacing", SPACINGS)
def test_uzunluklar_pozitif_ve_mm(spacing):
    """Uzunluklar pozitiftir ve mm cinsindendir (voksel sayılsaydı gövde ~27 çıkardı)."""
    graph, _ = build(spacing)
    assert all(e["length_mm"] > 0 for e in graph["edges"])
    total = sum(e["length_mm"] for e in graph["edges"])
    assert 100.0 < total < 160.0, total


@pytest.mark.parametrize("spacing", SPACINGS)
def test_semadan_gecer(spacing):
    """Çıktı gerçek graph.schema.json ve anlamsal kurallardan geçer."""
    graph, _ = build(spacing)
    assert validate_document("graph", graph) == []
    assert graph["voxel_spacing_mm"] == [float(s) for s in spacing]
    assert all(n["segment_id"] is None for n in graph["nodes"])  # segment atama Sprint 3


def test_anizotropik_govde_kaybolmaz():
    """Anizotropik vokselde gövde dalı korunur (izotropik yeniden örnekleme kontrolü).

    `skeletonize` voksellerin eşit kenarlı olduğunu varsayar; yeniden örnekleme olmadan
    0,8 × 0,8 × 1,5 mm'lik veride 40 mm'lik gövde 3,4 mm'ye düşüyordu.
    """
    graph, _ = build((0.8, 0.8, 1.5))
    longest_from_root = [e for e in graph["edges"] if e["from"] == graph["root_id"]]
    assert len(longest_from_root) == 1
    assert longest_from_root[0]["length_mm"] > 30.0


def test_en_buyuk_bilesen_ve_kapama():
    """Temizleme: kopuk gürültü atılır, küçük delik kapanır."""
    mask = y_pipe((1.0, 1.0, 1.0))
    mask[80:84, 50:54, 60:64] = True  # kopuk gürültü bloğu
    kept, count = largest_component(mask)
    assert count == 2
    assert not kept[80:84, 50:54, 60:64].any()
    holed = mask.copy()
    holed[45, 30, 20] = False
    assert close_holes(holed, 1)[45, 30, 20]
    cleaned, notes = clean_mask(mask)
    assert notes["components_before"] == 2
    assert notes["kept_voxels"] < notes["input_voxels"]
    del cleaned


def test_yaricap_alani_mm_cinsinden():
    """distance_transform_edt voksel aralığıyla ölçeklenir; merkezde yarıçap ~4 mm."""
    spacing = (0.8, 0.8, 1.5)
    mask = y_pipe(spacing)
    field = radius_field(mask, spacing)
    assert abs(field[45, 30, 20] - TRUNK_R) < max(spacing)
    skeleton = skeletonize_mask(mask)
    assert skeleton.sum() < mask.sum()


def test_kisa_uc_dallar_budanir():
    """3 mm'den kısa uç dallar silinir, uzun dallar kalır."""
    from src.graph.extract import Branch, SkeletonGraph

    coords = {i: np.zeros(3) for i in range(4)}
    branches = [
        Branch(0, 1, 20.0, 3.0, np.zeros((2, 3), dtype=int)),
        Branch(1, 2, 1.5, 0.5, np.zeros((2, 3), dtype=int)),  # kısa uç: silinmeli
        Branch(1, 3, 12.0, 2.0, np.zeros((2, 3), dtype=int)),
    ]
    graph = SkeletonGraph(coords=coords, branches=branches)
    parent = {1: 0, 2: 1, 3: 1}
    edges = {1: 0, 2: 1, 3: 2}
    kept_parent, kept_edges, removed = prune_short_leaves(parent, edges, graph, prune_mm=3.0)
    assert removed == 1
    assert 2 not in kept_parent and 2 not in kept_edges
    assert set(kept_parent) == {1, 3}

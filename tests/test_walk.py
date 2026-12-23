"""Simülasyon çekirdeği testleri (Weli Sprint 2). İlk beş test plandaki zorunlu testlerdir."""

from __future__ import annotations

import time

import numpy as np
import pytest

from src.sim.baselines import published_baseline, volume_baseline, volumes_from_segments
from src.sim.run import build_outputs
from src.sim.uncertainty import graph_perturbation, mc_interval
from src.sim.walk import prune, simulate, tree_from_graph, walk
from tools import validate
from tools.toy_tree import build_toy_tree

N = 100_000
TOL = 0.01


def make_graph(spec: list[tuple[int, int | None, float | None, int | None]], length=10.0) -> dict:
    """spec: (id, ebeveyn, ebeveyn kenarının yarıçapı, segment). Uzunluklar sabit."""
    kids = {nid: 0 for nid, *_ in spec}
    for _, parent, *_ in spec:
        if parent is not None:
            kids[parent] += 1
    nodes, edges = [], []
    for nid, parent, radius, seg in spec:
        kind = "root" if parent is None else ("leaf" if kids[nid] == 0 else "branch")
        nodes.append({"id": nid, "x": 0.0, "y": 0.0, "z": float(nid), "type": kind,
                      "segment_id": seg})  # fmt: skip
        if parent is not None:
            ln = length(nid) if callable(length) else length
            edges.append({"from": parent, "to": nid, "length_mm": ln, "radius_mm": radius})
    return {
        "schema_version": "1.0",
        "created_at": "2026-12-23T00:00:00Z",
        "case_id": "TOY-099",
        "source": {"dataset": "TOY", "mask_version": "test"},
        "voxel_spacing_mm": [1.0, 1.0, 1.0],
        "root_id": 0,
        "nodes": nodes,
        "edges": edges,
    }


@pytest.fixture(scope="module")
def toy():
    return build_toy_tree()


# --------------------------------------------------------------------------- zorunlu 5 test


def test_1_simetrik_agacta_esit_olasilik(toy):
    for k in (2, 3):
        frac = simulate(toy, k, N, seed=11).segment_fractions()
        assert sorted(frac) == list(range(1, 9))
        for s, p in frac.items():
            assert p == pytest.approx(1 / 8, abs=TOL), (k, s)


@pytest.mark.parametrize("k", [2, 3])
def test_2_yaricap_iki_katina_cikinca_pay_formul_kadar_artar(k):
    g = make_graph([(0, None, None, None), (1, 0, 2.0, 1), (2, 0, 1.0, 2)])
    expected = 2**k / (2**k + 1)  # k=2: 0.8, k=3: 8/9
    frac = simulate(g, k, N, seed=5).segment_fractions()
    assert frac[1] == pytest.approx(expected, abs=TOL)
    assert frac[2] == pytest.approx(1 - expected, abs=TOL)


def test_3_olasiliklar_toplami_bir_atanmamis_dahil():
    g = make_graph(
        [(0, None, None, None), (1, 0, 3.0, None), (2, 0, 2.0, 4),
         (3, 1, 2.0, 5), (4, 1, 1.5, None)]  # fmt: skip
    )
    with pytest.warns(UserWarning, match="Atanmamış"):
        res = simulate(g, 2, N, seed=2)
    assert res.unassigned_fraction > 0
    total = sum(res.segment_fractions().values()) + res.unassigned_fraction
    assert total == pytest.approx(1.0, abs=1e-12)


def test_4_ayni_tohum_ayni_sonuc_farkli_tohum_uyumlu(toy):
    a = simulate(toy, 2, N, seed=7)
    b = simulate(toy, 2, N, seed=7)
    c = simulate(toy, 2, N, seed=8)
    assert a.leaf_counts == b.leaf_counts
    assert a.leaf_counts != c.leaf_counts
    fa, fc = a.segment_fractions(), c.segment_fractions()
    for s in fa:
        assert fa[s] == pytest.approx(fc[s], abs=TOL)


def test_5_zincir_agacta_tum_hucreler_tek_yapraga(toy):
    g = make_graph([(0, None, None, None), (1, 0, 3.0, None), (2, 1, 2.0, None), (3, 2, 1.0, 6)])
    res = simulate(g, 3, 1000, seed=0)
    assert res.segment_counts == {6: 1000}
    assert res.unassigned_fraction == 0.0


# --------------------------------------------------------------------------- ek testler


def test_ucten_fazla_cocuklu_dallanma():
    g = make_graph([(0, None, None, None), (1, 0, 1.0, 1), (2, 0, 2.0, 2), (3, 0, 3.0, 3)])
    frac = simulate(g, 2, N, seed=3).segment_fractions()
    w = np.array([1, 4, 9]) / 14
    for s, p in zip((1, 2, 3), w, strict=True):
        assert frac[s] == pytest.approx(p, abs=TOL)


def test_buyuk_agacta_hiz(toy):
    simulate(toy, 2, 1000, seed=0)  # ısınma
    t = time.perf_counter()
    simulate(toy, 2, N, seed=0)
    assert time.perf_counter() - t < 3.0  # hedef < 1 sn; CI makinesi için pay


def test_hucre_kaybi_uzantisi():
    g = make_graph([(0, None, None, None), (1, 0, 1.0, 1), (2, 0, 1.0, 2)], length=10.0)
    res = simulate(g, 2, N, seed=4, loss_lambda=0.05)
    assert res.lost_fraction == pytest.approx(1 - np.exp(-0.5), abs=TOL)
    assert sum(res.segment_fractions().values()) == pytest.approx(1.0)
    with pytest.raises(ValueError):
        simulate(g, 4, 10, seed=0)


def test_budama_kisa_uclari_siler_ve_segment_tasir():
    # 1'in iki kısa ucu (3, 4) segment 7'de; budanınca 1 yaprak olur ve 7'yi devralır.
    lengths = {1: 20.0, 2: 20.0, 3: 1.5, 4: 1.0}
    g = make_graph(
        [(0, None, None, None), (1, 0, 2.0, None), (2, 0, 2.0, 2), (3, 1, 1.0, 7), (4, 1, 1.0, 7)],
        length=lambda nid: lengths[nid],
    )
    t = prune(tree_from_graph(g), 2.0)
    assert t.n == 3
    assert sorted(int(s) for s in t.segment[t.leaves()]) == [2, 7]
    assert prune(tree_from_graph(g), 0).n == 5


def test_yol_kaydi(toy):
    res = simulate(toy, 2, 5000, seed=1, n_paths=50)
    assert len(res.paths) == 50
    edges = {(e["from"], e["to"]) for e in toy["edges"]}
    seg = {n["id"]: n["segment_id"] for n in toy["nodes"]}
    for nodes, end in zip(res.paths, res.path_end_segments, strict=True):
        assert nodes[0] == toy["root_id"] and len(nodes) == 7  # derinlik 6
        assert all((a, b) in edges for a, b in zip(nodes, nodes[1:], strict=False))
        assert end == seg[nodes[-1]]


def test_mc_araligi_n_buyudukce_daralir(toy):
    tree = tree_from_graph(toy)
    widths = []
    for n in (2_000, 50_000):
        rng = np.random.default_rng(0)
        res = walk(tree, 2, n, rng)
        lo, hi = mc_interval(res, tree, [1], rng, n_boot=500)[1]
        assert lo <= res.segment_fractions()[1] <= hi
        widths.append(hi - lo)
    assert widths[1] < widths[0] / 3


def test_cizge_belirsizligi_ayri_ve_tekrarlanabilir(toy):
    a = graph_perturbation(toy, 2, list(range(1, 9)), seed=9, runs=20, n_cells=2000)
    b = graph_perturbation(toy, 2, list(range(1, 9)), seed=9, runs=20, n_cells=2000)
    assert a == b and a["runs"] == 20
    assert all(lo <= hi for lo, hi in zip(a["p_lo"], a["p_hi"], strict=True))


def test_tabanlar(tmp_path):
    assert volume_baseline({1: 1.0, 2: 3.0}) == {1: 0.25, 2: 0.75}
    with pytest.raises(ValueError):
        volume_baseline({1: 0.0})
    seg_doc = {"level": "segment", "segments": [{"id": 1, "volume_ml": 10.0}]}
    assert volumes_from_segments(seg_doc) == {1: 10.0}
    with pytest.raises(ValueError):
        volumes_from_segments({"level": "lobe", "segments": []})
    csv_path = tmp_path / "dagilim.csv"
    csv_path.write_text("segment_id,count\n6,30\n8,50\n1,20\n", encoding="utf-8")
    assert published_baseline(csv_path) == {1: 0.2, 6: 0.3, 8: 0.5}


@pytest.mark.parametrize("k", [2, 3])
def test_ciktilar_semaya_uygun(toy, k):
    seg_doc = {
        "level": "segment",
        "segments": [{"id": i, "volume_ml": 100.0 + 10 * i} for i in range(1, 9)],
    }
    sim, ctc = build_outputs(
        toy, k, n_cells=20_000, perturb_runs=10, perturb_cells=2000, n_boot=200,
        segments_doc=seg_doc, created_at="2026-12-23T00:00:00Z",
    )  # fmt: skip
    assert validate.validate_document("simulation", sim) == []
    assert validate.validate_document("ctc_paths", ctc) == []
    assert ctc["n_paths"] == 2000
    assert sum(s["baseline_p"] for s in sim["segments"]) == pytest.approx(1.0, abs=1e-5)

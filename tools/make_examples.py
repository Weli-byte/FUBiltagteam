"""docs/examples altındaki örnek dosyaları üretir (yapay veri; gerçek hasta verisi DEĞİL).

    python tools/make_examples.py

Üretilen:
  - 2 yapay vaka (TOY-001 simetrik, TOY-002 asimetrik): graph, simulation, ctc_paths, segments
  - TOY-003 (tools/toy_tree.py, 64 yaprak): graph, simulation (k = 2, k = 3), ctc_paths;
    simülasyon src/sim çekirdeğiyle üretilir
  - 3 hasta profili (P-001..P-003) ve her birine organ_risk
  - 1 model_coefficients örneği
  - Her şema için bilerek bozulmuş (gecersiz_*) örnekler

Sayılar biçimi göstermek içindir. TOY-001/002 simülasyon olasılıkları ağaçtaki r^k kuralından
analitik olarak hesaplanır; TOY-003 ise Sprint 2 simülasyon çekirdeğinin gerçek çıktısıdır.
Çıktı deterministiktir (sabit tohum, sabit created_at): tekrar çalıştırınca aynı dosyalar oluşur.
"""

from __future__ import annotations

import copy
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "examples"
CREATED_AT = "2026-12-03T00:00:00Z"
N_CELLS = 100_000


def write(schema: str, name: str, doc: dict) -> None:
    folder = OUT / schema
    folder.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    (folder / f"{name}.json").write_text(text, encoding="utf-8", newline="\n")


def r6(x: float) -> float:
    return round(x, 6)


# --------------------------------------------------------------------------- yapay ağaçlar

# Her düğüm: (id, ebeveyn, (x, y, z) mm RAS+, ebeveynden gelen kenarın yarıçapı mm, segment)
# Kökün ebeveyni ve yarıçapı None.
TOY_001 = [
    (0, None, (60.0, -10.0, 0.0), None, None),
    (1, 0, (45.0, 0.0, 15.0), 4.74, None),
    (2, 0, (80.0, 0.0, 15.0), 4.74, None),
    (3, 1, (35.0, 10.0, 30.0), 3.74, None),
    (4, 1, (50.0, 10.0, 35.0), 3.74, None),
    (5, 2, (75.0, 10.0, 35.0), 3.74, None),
    (6, 2, (95.0, 10.0, 30.0), 3.74, None),
    (7, 3, (30.0, 20.0, 45.0), 2.96, 1),
    (8, 3, (40.0, 25.0, 40.0), 2.96, 2),
    (9, 4, (48.0, 22.0, 50.0), 2.96, 3),
    (10, 4, (56.0, 25.0, 45.0), 2.96, 4),
    (11, 5, (70.0, 22.0, 50.0), 2.96, 5),
    (12, 5, (80.0, 25.0, 45.0), 2.96, 6),
    (13, 6, (92.0, 22.0, 50.0), 2.96, 7),
    (14, 6, (102.0, 25.0, 42.0), 2.96, 8),
]

TOY_002 = [
    (0, None, (60.0, -10.0, 0.0), None, None),
    (1, 0, (80.0, 0.0, 12.0), 5.0, None),  # sağ ana dal (kalın)
    (2, 0, (40.0, 0.0, 12.0), 4.0, None),  # sol ana dal
    (3, 1, (92.0, 8.0, 25.0), 4.0, None),
    (4, 1, (75.0, 12.0, 28.0), 3.2, None),
    (5, 2, (32.0, 10.0, 26.0), 3.0, None),
    (6, 2, (48.0, 12.0, 30.0), 3.0, None),
    (7, 3, (100.0, 15.0, 38.0), 3.0, 5),
    (8, 3, (95.0, 22.0, 45.0), 3.3, 8),
    (9, 4, (78.0, 20.0, 40.0), 2.5, 6),
    (10, 4, (70.0, 25.0, 42.0), 2.8, 7),
    (11, 5, (26.0, 18.0, 35.0), 2.0, 2),
    (12, 5, (34.0, 20.0, 40.0), 2.2, 3),
    (13, 6, (44.0, 20.0, 42.0), 2.4, 4),
    (14, 6, (52.0, 18.0, 36.0), 1.2, 1),
    (15, 6, (50.0, 24.0, 44.0), 1.0, None),  # segmenti atanmamış yaprak
]


def build_graph(case_id: str, spec: list) -> dict:
    children = {nid: [] for nid, *_ in spec}
    for nid, parent, *_ in spec:
        if parent is not None:
            children[parent].append(nid)
    pos = {nid: p for nid, _, p, _, _ in spec}
    nodes, edges = [], []
    for nid, parent, (x, y, z), radius, seg in spec:
        kind = "root" if parent is None else ("leaf" if not children[nid] else "branch")
        nodes.append({"id": nid, "x": x, "y": y, "z": z, "type": kind, "segment_id": seg})
        if parent is not None:
            length = math.dist(pos[parent], pos[nid])
            edges.append({"from": parent, "to": nid, "length_mm": r6(length), "radius_mm": radius})
    return {
        "schema_version": "1.0",
        "created_at": CREATED_AT,
        "case_id": case_id,
        "source": {"dataset": "TOY", "mask_version": "yapay-v1"},
        "voxel_spacing_mm": [0.8, 0.8, 1.0],
        "root_id": 0,
        "nodes": nodes,
        "edges": edges,
    }


def leaf_probabilities(graph: dict, k: int) -> dict[int, float]:
    """Kökten yaprağa: her dallanmada p(çocuk) = r^k / Σ r^k. Yaprak id -> olasılık."""
    kids: dict[int, list[tuple[int, float]]] = {n["id"]: [] for n in graph["nodes"]}
    for e in graph["edges"]:
        kids[e["from"]].append((e["to"], e["radius_mm"]))
    probs: dict[int, float] = {}
    stack = [(graph["root_id"], 1.0)]
    while stack:
        nid, p = stack.pop()
        if not kids[nid]:
            probs[nid] = p
            continue
        total = sum(r**k for _, r in kids[nid])
        stack.extend((c, p * r**k / total) for c, r in kids[nid])
    return probs


def build_simulation(graph: dict, k: int, volumes: dict[int, float] | None, perturb: bool) -> dict:
    seg_of = {n["id"]: n["segment_id"] for n in graph["nodes"]}
    seg_p: dict[int, float] = {}
    unassigned = 0.0
    for leaf, p in leaf_probabilities(graph, k).items():
        if seg_of[leaf] is None:
            unassigned += p
        else:
            seg_p[seg_of[leaf]] = seg_p.get(seg_of[leaf], 0.0) + p
    vol_total = sum(volumes.values()) if volumes else None
    segments = []
    for sid in sorted(seg_p):
        p = seg_p[sid]
        half = 1.96 * math.sqrt(p * (1 - p) / N_CELLS)  # Monte Carlo aralığına yaklaşım
        segments.append(
            {
                "id": sid,
                "p_mean": r6(p),
                "p_lo": r6(max(0.0, p - half)),
                "p_hi": r6(min(1.0, p + half)),
                "volume_ml": volumes[sid] if volumes else None,
                "baseline_p": r6(volumes[sid] / vol_total) if volumes else None,
            }
        )
    lobes = {
        "right": r6(sum(seg_p.get(i, 0.0) for i in (5, 6, 7, 8))),
        "left": r6(sum(seg_p.get(i, 0.0) for i in (2, 3, 4))),
        "caudate": r6(seg_p.get(1, 0.0)),
    }
    gp = None
    if perturb:
        gp = {
            "runs": 200,
            "p_lo": [r6(max(0.0, s["p_mean"] * 0.8)) for s in segments],
            "p_hi": [r6(min(1.0, s["p_mean"] * 1.2)) for s in segments],
        }
    return {
        "schema_version": "1.0",
        "created_at": CREATED_AT,
        "case_id": graph["case_id"],
        "params": {
            "k": k,
            "n_cells": N_CELLS,
            "seed": 1,
            "prune_mm": 0 if not perturb else 3,
            "radius_noise": None if not perturb else [0.85, 1.15],
            "loss_lambda": 0.0,
        },
        "segments": segments,
        "lobes": lobes,
        "unassigned_fraction": r6(unassigned),
        "graph_perturbation": gp,
    }


def build_ctc_paths(graph: dict, k: int, n_paths: int, seed: int) -> dict:
    rng = random.Random(seed)
    kids: dict[int, list[tuple[int, float]]] = {n["id"]: [] for n in graph["nodes"]}
    for e in graph["edges"]:
        kids[e["from"]].append((e["to"], e["radius_mm"]))
    seg_of = {n["id"]: n["segment_id"] for n in graph["nodes"]}
    paths = []
    for _ in range(n_paths):
        cur, nodes = graph["root_id"], [graph["root_id"]]
        while kids[cur]:
            options = kids[cur]
            cur = rng.choices([c for c, _ in options], weights=[r**k for _, r in options])[0]
            nodes.append(cur)
        paths.append({"end_segment": seg_of[cur], "nodes": nodes})
    return {
        "schema_version": "1.0",
        "created_at": CREATED_AT,
        "case_id": graph["case_id"],
        "n_paths": n_paths,
        "paths": paths,
    }


TOY_001_VOLUMES = {1: 25.0, 2: 110.0, 3: 120.0, 4: 160.0, 5: 210.0, 6: 230.0, 7: 260.0, 8: 300.0}


def build_segments_segment_level() -> dict:
    return {
        "schema_version": "1.0",
        "created_at": CREATED_AT,
        "case_id": "TOY-001",
        "level": "segment",
        "segments": [{"id": i, "volume_ml": v} for i, v in TOY_001_VOLUMES.items()],
        "method": "yapay-ornek",
        "notes": "Yapay hacimler; yalnızca biçim örneği.",
    }


def build_segments_lobe_level() -> dict:
    return {
        "schema_version": "1.0",
        "created_at": CREATED_AT,
        "case_id": "TOY-002",
        "level": "lobe",
        "segments": [
            {"id": "right", "volume_ml": 980.0},
            {"id": "left", "volume_ml": 410.0},
            {"id": "caudate", "volume_ml": 28.0},
        ],
        "method": "yapay-ornek",
        "notes": "Asgari güvenceli çıktı (sağ/sol lob) örneği.",
    }


# --------------------------------------------------------------------------- Katman 1 örnekleri

PROFILES = [
    # 58 yaş, rektum, MSI-yüksek, KRAS mutant (genel plandaki gösterim örneği)
    ("P-001", 58, "rectum", 45.2, 25.3, "MSI-H", 0.05, (1, 0, 1, 1, 0, 0)),
    ("P-002", 67, "colon", 6.1, 0.8, "MSS", 0.32, (0, 0, 1, 1, 0, 0)),
    ("P-003", 44, "colon", 8.8, 1.2, "MSS", 0.21, (0, 1, 1, 0, 1, 1)),
]
GENES = ("KRAS", "BRAF", "TP53", "APC", "SMAD4", "PIK3CA")


def build_profile(row: tuple) -> dict:
    pid, age, site, tmb, msi, status, fga, muts = row
    return {
        "schema_version": "1.0",
        "created_at": CREATED_AT,
        "profile_id": pid,
        "age": age,
        "primary_site": site,
        "tmb": tmb,
        "msi_score": msi,
        "msi_status": status,
        "fga": fga,
        "mutations": dict(zip(GENES, muts, strict=True)),
    }


ORGAN_RISKS = {
    "P-001": (
        [
            ("liver", 0.31, 0.24, 0.39, 0.52),
            ("lung", 0.22, 0.15, 0.30, 0.27),
            ("peritoneum", 0.12, 0.07, 0.18, 0.15),
            ("lymph_node", 0.25, 0.18, 0.33, 0.24),
        ],
        [([], 0.41), (["liver"], 0.17), (["lung"], 0.09), (["liver", "lung"], 0.06)],
        212,
    ),
    "P-002": (
        [
            ("liver", 0.55, 0.50, 0.60, 0.52),
            ("lung", 0.28, 0.24, 0.33, 0.27),
            ("peritoneum", 0.14, 0.11, 0.18, 0.15),
            ("lymph_node", 0.23, 0.19, 0.28, 0.24),
        ],
        [([], 0.29), (["liver"], 0.24), (["liver", "lung"], 0.12), (["lung"], 0.07)],
        1480,
    ),
    "P-003": (
        [
            ("liver", 0.47, 0.30, 0.65, 0.52),
            ("lung", 0.20, 0.09, 0.36, 0.27),
            ("peritoneum", 0.29, 0.14, 0.47, 0.15),
            ("lymph_node", 0.31, 0.16, 0.49, 0.24),
        ],
        [([], 0.27), (["liver"], 0.15), (["peritoneum"], 0.11), (["liver", "peritoneum"], 0.08)],
        18,  # küçük grup → uyarı
    ),
}


def build_organ_risk(pid: str) -> dict:
    organs, sets, n_similar = ORGAN_RISKS[pid]
    return {
        "schema_version": "1.0",
        "created_at": CREATED_AT,
        "profile_id": pid,
        "model_version": "layer1-ornek",
        "organs": [
            {"name": n, "p_mean": m, "p_lo": lo, "p_hi": hi, "baseline_p": b}
            for n, m, lo, hi, b in organs
        ],
        "sampled_sets": [{"organs": o, "p": p} for o, p in sets],
        "similar_patient_count": n_similar,
        "small_group_warning": n_similar < 30,
        "timed": False,
    }


FEATURES = [
    "age",
    "primary_rectum",
    "tmb_log",
    "msi_h",
    "fga",
    "kras",
    "braf",
    "tp53",
    "apc",
    "smad4",
    "pik3ca",
]
CHAIN = ["liver", "lung", "peritoneum", "lymph_node"]


def build_model_coefficients() -> dict:
    rng = random.Random(7)
    organs = {}
    for i, name in enumerate(CHAIN):
        n = len(FEATURES) + i
        intercept = r6(rng.uniform(-2.0, 0.0))
        coef = [r6(rng.gauss(0.0, 0.4)) for _ in range(n)]
        boot = [[r6(v + rng.gauss(0.0, 0.05)) for v in [intercept, *coef]] for _ in range(3)]
        organs[name] = {"intercept": intercept, "coef": coef, "bootstrap": boot}
    return {
        "schema_version": "1.0",
        "created_at": CREATED_AT,
        "model_version": "layer1-ornek",
        "features": FEATURES,
        "scaler": {
            "mean": [62.0, 0.3, 1.6, 0.07, 0.22, 0.5, 0.08, 0.7, 0.75, 0.15, 0.18],
            "scale": [12.0, 0.46, 0.7, 0.25, 0.14, 0.5, 0.27, 0.46, 0.43, 0.36, 0.38],
        },
        "chain_order": CHAIN,
        "organs": organs,
    }


# --------------------------------------------------------------------------- geçersiz örnekler


def invalid_examples(valid: dict[str, dict]) -> dict[str, dict[str, dict]]:
    """Her şema için bilerek bozulmuş örnekler. Anahtar: dosya adındaki açıklama."""

    def mutate(doc: dict, fn) -> dict:
        d = copy.deepcopy(doc)
        fn(d)
        return d

    g, s, c = valid["graph"], valid["simulation"], valid["ctc_paths"]
    seg, prof, risk, mc = (
        valid["segments"],
        valid["profile"],
        valid["organ_risk"],
        valid["model_coefficients"],
    )

    def two_parents(d):
        d["edges"].append({"from": 2, "to": 3, "length_mm": 10.0, "radius_mm": 2.0})

    def bad_mc_chain(d):
        d["organs"]["lung"]["coef"] = d["organs"]["lung"]["coef"][:-1]

    return {
        "graph": {
            "negatif_yaricap": mutate(g, lambda d: d["edges"][0].update(radius_mm=-1.5)),
            "iki_ebeveynli_dugum": mutate(g, two_parents),
            "segment_9": mutate(g, lambda d: d["nodes"][-1].update(segment_id=9)),
        },
        "simulation": {
            "yuzde_olcegi": mutate(s, lambda d: d["segments"][0].update(p_mean=12.5)),
            "toplam_1_degil": mutate(s, lambda d: d.update(unassigned_fraction=0.2)),
            "k_4": mutate(s, lambda d: d["params"].update(k=4)),
        },
        "ctc_paths": {
            "n_paths_uyumsuz": mutate(c, lambda d: d.update(n_paths=d["n_paths"] + 1)),
            "bos_yol": mutate(c, lambda d: d["paths"][0].update(nodes=[])),
        },
        "segments": {
            "negatif_hacim": mutate(seg, lambda d: d["segments"][0].update(volume_ml=-5.0)),
            "lob_seviyesinde_sayi_id": mutate(seg, lambda d: d.update(level="lobe")),
        },
        "profile": {
            "primary_site_gecersiz": mutate(prof, lambda d: d.update(primary_site="colorectal")),
            "msi_tutarsiz": mutate(prof, lambda d: d.update(msi_status="MSS")),
            "created_at_yok": mutate(prof, lambda d: d.pop("created_at")),
        },
        "organ_risk": {
            "kucuk_grup_uyarisi_yok": mutate(
                risk, lambda d: d.update(similar_patient_count=12, small_group_warning=False)
            ),
            "aralik_ters": mutate(risk, lambda d: d["organs"][0].update(p_lo=0.9)),
        },
        "model_coefficients": {
            "zincir_boyutu_yanlis": mutate(mc, bad_mc_chain),
            "sifir_olcek": mutate(mc, lambda d: d["scaler"]["scale"].__setitem__(0, 0)),
        },
    }


def main() -> None:
    g1, g2 = build_graph("TOY-001", TOY_001), build_graph("TOY-002", TOY_002)
    write("graph", "gecerli_toy_001", g1)
    write("graph", "gecerli_toy_002", g2)

    sim1 = build_simulation(g1, k=2, volumes=TOY_001_VOLUMES, perturb=False)
    sim2 = build_simulation(g2, k=3, volumes=None, perturb=True)
    write("simulation", "gecerli_toy_001_k2", sim1)
    write("simulation", "gecerli_toy_002_k3", sim2)

    write("ctc_paths", "gecerli_toy_001", build_ctc_paths(g1, k=2, n_paths=40, seed=1))
    write("ctc_paths", "gecerli_toy_002", build_ctc_paths(g2, k=3, n_paths=40, seed=1))

    # TOY-003: derinlik 6 ikili ağaç; simülasyon gerçek çekirdekle (src/sim) üretilir.
    from src.sim.run import build_outputs
    from tools.toy_tree import build_toy_tree

    g3 = build_toy_tree(created_at=CREATED_AT)
    write("graph", "gecerli_toy_003", g3)
    for k in (2, 3):
        sim3, ctc3 = build_outputs(g3, k, n_paths=200, created_at=CREATED_AT)
        write("simulation", f"gecerli_toy_003_k{k}", sim3)
        if k == 2:
            write("ctc_paths", "gecerli_toy_003", ctc3)

    seg1 = build_segments_segment_level()
    write("segments", "gecerli_toy_001", seg1)
    write("segments", "gecerli_toy_002_lob", build_segments_lobe_level())

    profiles = [build_profile(row) for row in PROFILES]
    for p in profiles:
        write("profile", f"gecerli_{p['profile_id'].lower().replace('-', '_')}", p)
    risks = [build_organ_risk(p["profile_id"]) for p in profiles]
    for r in risks:
        write("organ_risk", f"gecerli_{r['profile_id'].lower().replace('-', '_')}", r)

    mc = build_model_coefficients()
    write("model_coefficients", "gecerli_ornek", mc)

    valid = {
        "graph": g1,
        "simulation": sim1,
        "ctc_paths": build_ctc_paths(g1, k=2, n_paths=40, seed=1),
        "segments": seg1,
        "profile": profiles[0],
        "organ_risk": risks[0],
        "model_coefficients": mc,
    }
    for schema, cases in invalid_examples(valid).items():
        for label, doc in cases.items():
            write(schema, f"gecersiz_{label}", doc)
    print(f"Örnekler yazıldı: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

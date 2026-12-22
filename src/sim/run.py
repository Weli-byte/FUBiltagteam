"""graph.json -> simulation.json + ctc_paths.json.

    python -m src.sim.run GRAPH.json --k 2 --out results/sim/ [--segments SEGMENTS.json]

Ana koşu: N hücre (varsayılan 100.000), hücre uçta durur (loss_lambda = 0), budama yok.
``params.radius_noise`` ana koşuda kullanılmaz; çizge belirsizliği hesaplandıysa onun yarıçap
aralığını belgeler (hesaplanmadıysa null).
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from src.sim.baselines import volume_baseline, volumes_from_segments
from src.sim.uncertainty import graph_perturbation, mc_interval
from src.sim.walk import prune, simulate, tree_from_graph

RIGHT, LEFT, CAUDATE = (5, 6, 7, 8), (2, 3, 4), (1,)


def r6(x: float) -> float:
    return round(float(x), 6)


def now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_outputs(
    graph: Mapping,
    k: int,
    *,
    n_cells: int = 100_000,
    seed: int = 1,
    prune_mm: float = 0.0,
    loss_lambda: float = 0.0,
    segments_doc: Mapping | None = None,
    perturb_runs: int = 200,
    perturb_cells: int = 20_000,
    radius_noise: tuple[float, float] = (0.85, 1.15),
    prune_options: tuple[float, ...] = (2.0, 3.0),
    n_boot: int = 1000,
    n_paths: int = 2000,
    created_at: str | None = None,
    graph_sha256: str | None = None,
) -> tuple[dict, dict]:
    """Şemaya uygun (simulation, ctc_paths) sözlükleri üretir. perturb_runs = 0 -> null."""
    created_at = created_at or now_iso()
    rng = np.random.default_rng(seed)
    tree = prune(tree_from_graph(graph), prune_mm)
    res = simulate(
        graph,
        k,
        n_cells,
        seed,
        prune_mm=prune_mm,
        loss_lambda=loss_lambda,
        n_paths=n_paths,
        rng=rng,
    )
    seg_ids = sorted({int(s) for s in tree.segment[tree.leaves()] if s > 0})
    frac = res.segment_fractions()
    mc = mc_interval(res, tree, seg_ids, rng, n_boot=n_boot)

    volumes = volumes_from_segments(segments_doc) if segments_doc else None
    base = volume_baseline(volumes) if volumes else None

    segments = []
    for s in seg_ids:
        p = r6(frac.get(s, 0.0))
        lo, hi = mc[s]
        segments.append(
            {
                "id": s,
                "p_mean": p,
                "p_lo": min(r6(lo), p),
                "p_hi": max(r6(hi), p),
                "volume_ml": volumes.get(s) if volumes else None,
                "baseline_p": r6(base[s]) if base and s in base else None,
            }
        )

    gp = None
    if perturb_runs > 0:
        raw = graph_perturbation(
            graph,
            k,
            seg_ids,
            seed,
            runs=perturb_runs,
            n_cells=perturb_cells,
            radius_noise=radius_noise,
            prune_options=prune_options,
            loss_lambda=loss_lambda,
        )
        gp = {
            "runs": raw["runs"],
            "p_lo": [r6(v) for v in raw["p_lo"]],
            "p_hi": [r6(v) for v in raw["p_hi"]],
        }

    def lobe(ids: tuple[int, ...]) -> float:
        return r6(sum(frac.get(i, 0.0) for i in ids))

    params = {
        "k": k,
        "n_cells": n_cells,
        "seed": seed,
        "prune_mm": prune_mm,
        "radius_noise": list(radius_noise) if gp else None,
        "loss_lambda": loss_lambda,
    }
    sim: dict = {"schema_version": "1.0", "created_at": created_at, "case_id": graph["case_id"]}
    if graph_sha256:
        sim["graph_sha256"] = graph_sha256
    sim |= {
        "params": params,
        "segments": segments,
        "lobes": {"right": lobe(RIGHT), "left": lobe(LEFT), "caudate": lobe(CAUDATE)},
        "unassigned_fraction": r6(res.unassigned_fraction),
    }
    if loss_lambda > 0:
        sim["lost_fraction"] = r6(res.lost_fraction)
    sim["graph_perturbation"] = gp

    ctc = {
        "schema_version": "1.0",
        "created_at": created_at,
        "case_id": graph["case_id"],
        "n_paths": len(res.paths),
        "paths": [
            {"end_segment": seg, "nodes": nodes}
            for nodes, seg in zip(res.paths, res.path_end_segments, strict=True)
        ],
    }
    return sim, ctc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Karaciğer içi hücre yürüyüşü simülasyonu")
    ap.add_argument("graph", type=Path, help="graph.json")
    ap.add_argument("--k", type=int, choices=(2, 3), required=True)
    ap.add_argument("--out", type=Path, required=True, help="çıktı klasörü")
    ap.add_argument("--n-cells", type=int, default=100_000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--prune-mm", type=float, default=0.0)
    ap.add_argument("--loss-lambda", type=float, default=0.0)
    ap.add_argument("--segments", type=Path, help="segments.json (hacim tabanı için)")
    ap.add_argument("--perturb-runs", type=int, default=200)
    ap.add_argument("--n-paths", type=int, default=2000)
    a = ap.parse_args(argv)

    raw = a.graph.read_bytes()
    graph = json.loads(raw.decode("utf-8"))
    seg_doc = json.loads(a.segments.read_text(encoding="utf-8")) if a.segments else None
    sim, ctc = build_outputs(
        graph,
        a.k,
        n_cells=a.n_cells,
        seed=a.seed,
        prune_mm=a.prune_mm,
        loss_lambda=a.loss_lambda,
        segments_doc=seg_doc,
        perturb_runs=a.perturb_runs,
        n_paths=a.n_paths,
        graph_sha256=hashlib.sha256(raw).hexdigest(),
    )
    a.out.mkdir(parents=True, exist_ok=True)
    stem = f"{graph['case_id'].lower().replace('-', '_')}_k{a.k}"
    for name, doc in ((f"simulation_{stem}.json", sim), (f"ctc_paths_{stem}.json", ctc)):
        text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
        (a.out / name).write_text(text, encoding="utf-8", newline="\n")
        print(f"yazıldı: {a.out / name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

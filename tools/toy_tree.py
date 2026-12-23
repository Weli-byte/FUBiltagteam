"""Yapay portal ven ağacı üreticisi (gerçek hasta verisi DEĞİL; simülasyon testleri için).

    python tools/toy_tree.py --out docs/examples/graph/gecerli_toy_003.json

İkili ağaç, derinlik 6 (64 yaprak). Yapraklar soldan sağa 8'erli bloklar hâlinde segment 1–8'e
eşit dağıtılır. Kökten çıkan dalların yarıçapı 6 mm × 0,79; her dallanmada çocuk yarıçapı
ebeveynin 0,79 katı (Murray'ye yakın: 2^(-1/3) ≈ 0,794). Kenar uzunlukları 10–30 mm arası
rastgele (tohumlu). Koordinatlar RAS+ mm; yalnızca görselleştirme içindir.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

CREATED_AT = "2026-12-23T00:00:00Z"


def r6(x: float) -> float:
    return round(x, 6)


def build_toy_tree(
    depth: int = 6,
    root_radius: float = 6.0,
    ratio: float = 0.79,
    length_range: tuple[float, float] = (10.0, 30.0),
    seed: int = 3,
    case_id: str = "TOY-003",
    n_segments: int = 8,
    created_at: str = CREATED_AT,
) -> dict:
    """graph.json şemasına uygun ikili ağaç sözlüğü döndürür."""
    n_leaves = 2**depth
    if n_leaves % n_segments:
        raise ValueError("yaprak sayısı segment sayısına tam bölünmeli")
    per_seg = n_leaves // n_segments
    rng = random.Random(seed)
    nodes: list[dict] = [
        {"id": 0, "x": 60.0, "y": -10.0, "z": 0.0, "type": "root", "segment_id": None}
    ]
    edges: list[dict] = []
    leaf_counter = 0

    def grow(pid: int, pos: tuple[float, float, float], level: int, azimuth: float) -> None:
        nonlocal leaf_counter
        spread = math.pi / (2 ** (level + 1))
        for side in (-1, 1):
            az = azimuth + side * spread
            length = rng.uniform(*length_range)
            elev = math.radians(35.0)
            d = (math.cos(az) * math.cos(elev), math.sin(elev), math.sin(az) * math.cos(elev))
            child = tuple(p + length * u for p, u in zip(pos, d, strict=True))
            cid = len(nodes)
            is_leaf = level + 1 == depth
            seg = None
            if is_leaf:
                seg = leaf_counter // per_seg + 1
                leaf_counter += 1
            nodes.append(
                {
                    "id": cid,
                    "x": r6(child[0]),
                    "y": r6(child[1]),
                    "z": r6(child[2]),
                    "type": "leaf" if is_leaf else "branch",
                    "segment_id": seg,
                }
            )
            edges.append(
                {
                    "from": pid,
                    "to": cid,
                    "length_mm": r6(length),
                    "radius_mm": r6(root_radius * ratio ** (level + 1)),
                }
            )
            if not is_leaf:
                grow(cid, child, level + 1, az)

    grow(0, (60.0, -10.0, 0.0), 0, math.pi / 2)
    return {
        "schema_version": "1.0",
        "created_at": created_at,
        "case_id": case_id,
        "source": {"dataset": "TOY", "mask_version": "yapay-ikili-d6"},
        "voxel_spacing_mm": [0.8, 0.8, 1.0],
        "root_id": 0,
        "nodes": nodes,
        "edges": edges,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--depth", type=int, default=6)
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args(argv)
    doc = build_toy_tree(depth=a.depth, seed=a.seed)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    a.out.write_text(text, encoding="utf-8", newline="\n")
    print(f"yazıldı: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Taban tahminler (RS1 karşılaştırması için).

1. Hacim-orantılı taban: p(segment) = segment hacmi / toplam hacim. Hacimler Sprint 3'te Kübra'nın
   segments.json dosyasından gelir.
2. Genel ortalama: yayınlanmış segment dağılımı (İdil'in CSV'si gelince). Beklenen CSV sütunları:
   ``segment_id`` (1–8) ve ``p`` (0–1) veya ``count`` (vaka sayısı). Değerler 1'e normalize edilir.
"""

from __future__ import annotations

import csv
from collections.abc import Mapping
from pathlib import Path


def _normalize(values: Mapping[int, float]) -> dict[int, float]:
    if any(v < 0 for v in values.values()):
        raise ValueError("negatif değer olamaz")
    total = float(sum(values.values()))
    if total <= 0:
        raise ValueError("toplam sıfırdan büyük olmalı")
    return {int(s): float(v) / total for s, v in sorted(values.items())}


def volume_baseline(volumes_ml: Mapping[int, float]) -> dict[int, float]:
    """Hacim-orantılı taban: segment -> olasılık (toplam 1)."""
    return _normalize(volumes_ml)


def volumes_from_segments(doc: Mapping) -> dict[int, float]:
    """segments.json -> {segment: ml}. Yalnızca segment düzeyi (level = "segment") kabul edilir."""
    if doc.get("level") != "segment":
        raise ValueError("hacim tabanı için segment düzeyinde segments.json gerekir")
    return {int(s["id"]): float(s["volume_ml"]) for s in doc["segments"]}


def published_baseline(path: str | Path) -> dict[int, float]:
    """Yayınlanmış segment dağılımı CSV'sinden genel ortalama taban."""
    values: dict[int, float] = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            col = "p" if row.get("p") not in (None, "") else "count"
            sid = int(row["segment_id"])
            if not 1 <= sid <= 8:
                raise ValueError(f"segment_id 1–8 olmalı (bulunan {sid})")
            values[sid] = values.get(sid, 0.0) + float(row[col])
    return _normalize(values)

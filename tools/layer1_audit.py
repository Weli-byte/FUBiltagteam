#!/usr/bin/env python3
"""İdil'in msk_sutun_tablosu.csv dosyasını Katman 1 karar kuralına göre oku.

Tahmin yok. Sütun adı tabloda yoksa BELİRSIZ yazar.
Yol A: kolorektal alt kümede ≥500 hastada organ + zaman (veya güvenilir sıra).
Aksi Yol B.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


NEEDLES = {
    "yas": ("age", "yaş", "yas", "age_at_sequencing"),
    "primer_yer": ("primary_site", "primer", "colon", "rectum", "oncotree", "cancer_type"),
    "tmb": ("tmb",),
    "msi": ("msi", "msisensor"),
    "fga": ("fga", "fraction_genome"),
    "wgd": ("wgd", "genome_doubl"),
    "ornek_turu": ("sample_type", "örnek", "ornek", "primary", "metastasis"),
    "zaman": (
        "time",
        "zaman",
        "months",
        "date",
        "sira",
        "sıra",
        "sequence",
        "age_at_evidence_of_mets",
    ),
    "kras": ("kras",),
    "braf": ("braf",),
    "tp53": ("tp53",),
    "apc": ("apc",),
    "smad4": ("smad4",),
    "pik3ca": ("pik3ca",),
}


def load_headers(path: Path) -> list[str]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle)
        try:
            return next(reader)
        except StopIteration:
            raise SystemExit(f"Boş dosya: {path}") from None


def match(headers: list[str], needles: tuple[str, ...]) -> list[str]:
    hits: list[str] = []
    lower = [(h, h.lower()) for h in headers]
    for original, h in lower:
        if any(n in h for n in needles):
            hits.append(original)
    return hits


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", type=Path)
    args = parser.parse_args()
    headers = load_headers(args.csv_path)
    print(f"sütun sayısı: {len(headers)}")
    print("sütunlar:", ", ".join(headers))
    print()
    for key, needles in NEEDLES.items():
        hits = match(headers, needles)
        if hits:
            print(f"{key}: BULUNDU → {hits}")
        else:
            print(f"{key}: BELİRSIZ (tabloda eşleşen ad yok; İdil'e sor, uydurma)")
    print()
    print("Karar kuralı: zaman/sıra sütunu yoksa veya kolorektal n_zaman < 500 ise Yol B.")
    print("Bu betik n sayısını tek başına hesaplamaz; hasta tablosu (msk_crc.csv) Sprint 2.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""MSD NIfTI etiketlerindeki benzersiz değerleri say (uydurma yok).

Örnek:
  python tools/inspect_msd_labels.py /yol/Task08_HepaticVessel/labelsTr --limit 5
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import numpy as np


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("labels_dir", type=Path)
    parser.add_argument("--limit", type=int, default=5, help="kaç dosya taranacak")
    args = parser.parse_args()
    files = sorted(p for p in args.labels_dir.glob("*.nii.gz") if not p.name.startswith("._"))
    if not files:
        raise SystemExit(f"NIfTI yok: {args.labels_dir}")
    import nibabel as nib

    global_counts: Counter[int] = Counter()
    for path in files[: args.limit]:
        data = np.asanyarray(nib.load(str(path)).dataobj)
        values, counts = np.unique(data, return_counts=True)
        print(f"{path.name}: {dict(zip(values.tolist(), counts.tolist(), strict=True))}")
        for v, c in zip(values.tolist(), counts.tolist(), strict=True):
            global_counts[int(v)] += int(c)
    print("toplam (taranan dosyalar):", dict(sorted(global_counts.items())))
    print("Not: sınıf adını bu sayılardan uydurma; dataset.json / belgeye bak.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

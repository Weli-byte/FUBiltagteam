#!/usr/bin/env python3
"""TotalSegmentator taban çizgisi: test vakalarında Dice (Sprint 2, Kübra).

Araştırma prototipi — klinik karar aracı değildir.

İdil'in ürettiği TotalSegmentator maskelerini elle etiketlerle karşılaştırır.
Sprint 5'te nnU-Net ince ayarı bu tabloyla kıyaslanır.

Eşleştirme:
    TS `liver`                        ↔ elle `liver`
    TS `portal_vein_and_splenic_vein` ↔ elle `portal_vein`

**Dikkat:** TS sınıfı portal ven ile dalak venini birlikte verir; dalak veni karaciğerin
dışındadır ve elle etiketli portal maskede yoktur. Bu yüzden iki Dice hesaplanır:
tüm hacimde (`dice`) ve karaciğer maskesiyle sınırlandırılmış (`dice_liver_only`).
Adil karşılaştırma ikincisidir; ikisi de tabloya yazılır.

Girdi : data/masks/<veri_seti>/<CASE>/{liver,portal_vein}.nii.gz ve data/masks/ts/<CASE>/*.nii.gz
Çıktı : results/ts_dice.csv

Kullanım:
    python tools/ts_dice.py                 # docs/splits/test_cases.txt varsa onu kullanır
    python tools/ts_dice.py --all
    python tools/ts_dice.py --case CRLM-003
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results"
TEST_LIST = ROOT / "docs" / "splits" / "test_cases.txt"

PAIRS = (
    ("liver", "liver"),
    ("portal_vein", "portal_vein_and_splenic_vein"),
)


def load(path: Path):
    import nibabel as nib

    image = nib.as_closest_canonical(nib.load(path))
    return np.asanyarray(image.dataobj).astype(bool), image


def dice(a: np.ndarray, b: np.ndarray) -> float:
    total = int(a.sum()) + int(b.sum())
    if total == 0:
        return float("nan")
    return float(2 * int(np.count_nonzero(a & b)) / total)


def volume_ml(mask: np.ndarray, image) -> float:
    voxel = abs(float(np.linalg.det(image.affine[:3, :3])))
    return round(int(mask.sum()) * voxel / 1000.0, 3)


def case_row(case_id: str) -> list[dict[str, object]]:
    dataset = case_id.split("-")[0].lower()
    manual_dir = DATA / "masks" / dataset / case_id
    ts_dir = DATA / "masks" / "ts" / case_id
    rows: list[dict[str, object]] = []
    liver_mask = None
    liver_path = manual_dir / "liver.nii.gz"
    if liver_path.exists():
        liver_mask, _ = load(liver_path)
    for manual_name, ts_name in PAIRS:
        manual_path = manual_dir / f"{manual_name}.nii.gz"
        ts_path = ts_dir / f"{ts_name}.nii.gz"
        row: dict[str, object] = {
            "case_id": case_id,
            "class_manual": manual_name,
            "class_ts": ts_name,
            "dice": "",
            "dice_liver_only": "",
            "volume_manual_ml": "",
            "volume_ts_ml": "",
            "note": "",
        }
        if not manual_path.exists() or not ts_path.exists():
            missing = [p.name for p in (manual_path, ts_path) if not p.exists()]
            row["note"] = f"dosya yok: {', '.join(missing)}"
            rows.append(row)
            continue
        manual, manual_image = load(manual_path)
        predicted, predicted_image = load(ts_path)
        if manual.shape != predicted.shape:
            row["note"] = f"şekil uyuşmuyor {manual.shape} / {predicted.shape}"
            rows.append(row)
            continue
        row["dice"] = round(dice(manual, predicted), 4)
        row["volume_manual_ml"] = volume_ml(manual, manual_image)
        row["volume_ts_ml"] = volume_ml(predicted, predicted_image)
        if liver_mask is not None and liver_mask.shape == manual.shape:
            row["dice_liver_only"] = round(dice(manual & liver_mask, predicted & liver_mask), 4)
        elif manual_name != "liver":
            row["note"] = "karaciğer maskesi yok: yalnızca tüm hacim Dice'ı"
        if manual_name == "portal_vein":
            row["note"] = (
                (row["note"] + "; ") if row["note"] else ""
            ) + "TS sınıfı dalak venini de içerir"
        rows.append(row)
    return rows


def pick_cases(args) -> list[str]:
    if args.case:
        return list(args.case)
    if not args.all and TEST_LIST.exists():
        lines = TEST_LIST.read_text(encoding="utf-8").splitlines()
        return [line.strip() for line in lines if line.strip()]
    return sorted(folder.name for folder in (DATA / "masks" / "ts").glob("*") if folder.is_dir())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TotalSegmentator Dice taban çizgisi.")
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--all", action="store_true", help="TS maskesi olan tüm vakalar")
    args = parser.parse_args(argv)

    cases = pick_cases(args)
    if not cases:
        raise SystemExit(
            "Vaka yok: data/masks/ts altını veya docs/splits/test_cases.txt kontrol et"
        )

    rows: list[dict[str, object]] = []
    for i, case_id in enumerate(cases, 1):
        print(f"[{i}/{len(cases)}] {case_id}", flush=True)
        rows += case_row(case_id)

    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with (OUT / "ts_dice.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    scored = [r for r in rows if r["dice"] != ""]
    for manual_name, _ in PAIRS:
        values = [float(r["dice"]) for r in scored if r["class_manual"] == manual_name]
        if values:
            inside = [
                float(r["dice_liver_only"])
                for r in scored
                if r["class_manual"] == manual_name and r["dice_liver_only"] != ""
            ]
            extra = f", karaciğer içi ortalama {np.mean(inside):.3f}" if inside else ""
            print(
                f"{manual_name}: {len(values)} vaka, Dice ortalama {np.mean(values):.3f}"
                f" (medyan {np.median(values):.3f}){extra}"
            )
    print(f"{len(scored)}/{len(rows)} karşılaştırma yapıldı → results/ts_dice.csv")
    return 0 if scored else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""İdil'in NIfTI tesliminden nnU-Net veri setlerini kurar (Sprint 2, Kübra).

Araştırma prototipi — klinik karar aracı değildir.

Girdi:
    data/nifti/<veri_seti>/<CASE>/ct.nii.gz
    data/masks/<veri_seti>/<CASE>/{liver,tumor,portal_vein,hepatic_vein,vessel_merged}.nii.gz
    docs/label_map.csv  (sınıf → ortak ad eşlemesi; yalnızca belgeleme/denetim için)
    docs/splits/test_cases.txt  (varsa; yoksa tüm vakalar eğitim havuzuna girer)

Çıktı:
    $nnUNet_raw/Dataset101_LiverTumor   (0 arka plan, 1 liver, 2 tumor)
    $nnUNet_raw/Dataset102_LiverVessel  (0 arka plan, 1 portal_vein, 2 hepatic_vein, 3 tumor)
    results/skipped.csv                 (atlanan vakalar ve nedenleri)
    results/case_label_coverage.csv     (hangi vakada hangi sınıf var)

Kurallar: görüntü adı `CASE_0000.nii.gz` (0000 = kanal), etiket `CASE.nii.gz`;
test vakaları `imagesTs/` + `labelsTs/` altına gider ve nnU-Net eğitimine **girmez**.

Kullanım:
    python tools/make_nnunet_dataset.py --dataset 101
    python tools/make_nnunet_dataset.py --dataset 102 --merged as-portal
    python tools/make_nnunet_dataset.py --dataset both --dry-run
Sonra:
    nnUNetv2_plan_and_preprocess -d 101 --verify_dataset_integrity
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results"
TEST_LIST = ROOT / "docs" / "splits" / "test_cases.txt"
LABEL_MAP = ROOT / "docs" / "label_map.csv"

# Veri seti tanımları: ortak ad → nnU-Net etiket numarası (yazım sırası = öncelik).
DATASETS = {
    "101": {
        "name": "Dataset101_LiverTumor",
        "labels": {"background": 0, "liver": 1, "tumor": 2},
        "required": ("liver",),
        "order": ("liver", "tumor"),
    },
    "102": {
        "name": "Dataset102_LiverVessel",
        "labels": {"background": 0, "portal_vein": 1, "hepatic_vein": 2, "tumor": 3},
        "required": ("portal_vein",),
        "order": ("portal_vein", "hepatic_vein", "tumor"),
    },
}
GEOMETRY_TOL = 0.08  # mm; İdil'in dönüşüm betiğiyle aynı tolerans


def raw_root() -> Path:
    raw = os.environ.get("nnUNet_raw")
    if not raw:
        raise SystemExit("nnUNet_raw tanımlı değil. Önce tools/env_check.py çalıştır.")
    path = Path(raw)
    path.mkdir(parents=True, exist_ok=True)
    return path


def read_test_cases() -> set[str]:
    if not TEST_LIST.exists():
        return set()
    lines = TEST_LIST.read_text(encoding="utf-8").splitlines()
    return {line.strip() for line in lines if line.strip()}


def read_label_map() -> list[dict[str, str]]:
    if not LABEL_MAP.exists():
        return []
    with LABEL_MAP.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def case_folders() -> list[tuple[str, Path, Path]]:
    """(vaka kimliği, ct yolu, maske klasörü) listesi."""
    out = []
    for ct in sorted((DATA / "nifti").glob("*/*/ct.nii.gz")):
        case_id = ct.parent.name
        masks = DATA / "masks" / ct.parent.parent.name / case_id
        out.append((case_id, ct, masks))
    return out


def load(path: Path):
    import nibabel as nib

    return nib.as_closest_canonical(nib.load(path))


def geometry_matches(reference, other) -> bool:
    return reference.shape == other.shape and np.allclose(
        reference.affine, other.affine, atol=GEOMETRY_TOL, rtol=0
    )


def available_masks(folder: Path) -> dict[str, Path]:
    return {
        path.name[: -len(".nii.gz")]: path
        for path in sorted(folder.glob("*.nii.gz"))
        if path.name.endswith(".nii.gz")
    }


def build_label_volume(
    spec: dict, masks: dict[str, Path], reference, merged: str
) -> tuple[np.ndarray, dict[str, int], list[str]]:
    """Sınıf maskelerini tek tam sayı hacme yazar. (hacim, sınıf voksel sayıları, notlar)."""
    import nibabel as nib

    volume = np.zeros(reference.shape, dtype=np.uint8)
    counts: dict[str, int] = {}
    notes: list[str] = []
    names = list(spec["order"])
    if "vessel_merged" in masks and spec["name"].endswith("LiverVessel"):
        if merged == "as-portal":
            names.insert(0, "vessel_merged")
            notes.append("vessel_merged portal_vein etiketiyle yazıldı")
        else:
            notes.append("vessel_merged var; bu vaka atlandı (--merged as-portal ile dahil edilir)")
            raise _SkipCase("vessel_merged: portal/hepatik ayrımı yok")
    for name in names:
        path = masks.get(name)
        if path is None:
            counts[name] = 0
            continue
        image = load(path)
        if not geometry_matches(reference, image):
            raise _SkipCase(f"{name}: geometri uyuşmuyor ({image.shape} / {reference.shape})")
        array = np.asanyarray(image.dataobj)
        if not np.isin(np.unique(array), [0, 1]).all():
            raise _SkipCase(f"{name}: ikili maske değil")
        binary = array.astype(bool)
        target = "portal_vein" if name == "vessel_merged" else name
        overlap = int(np.count_nonzero(binary & (volume > 0)))
        if overlap:
            notes.append(f"{name}: {overlap} voksel önceki sınıfın üzerine yazıldı")
        volume[binary] = spec["labels"][target]
        counts[name] = int(np.count_nonzero(binary))
    del nib
    return volume, counts, notes


class _SkipCase(Exception):
    """Vaka atlanır ve nedeni skipped.csv'ye yazılır."""


def save_case(
    spec_root: Path, case_id: str, ct, volume: np.ndarray, reference, is_test: bool
) -> None:
    import nibabel as nib

    images = spec_root / ("imagesTs" if is_test else "imagesTr")
    labels = spec_root / ("labelsTs" if is_test else "labelsTr")
    images.mkdir(parents=True, exist_ok=True)
    labels.mkdir(parents=True, exist_ok=True)
    nib.save(ct, images / f"{case_id}_0000.nii.gz")
    label_image = nib.Nifti1Image(volume, reference.affine, dtype=np.uint8)
    label_image.header.set_xyzt_units("mm")
    nib.save(label_image, labels / f"{case_id}.nii.gz")


def write_dataset_json(spec_root: Path, spec: dict, n_training: int) -> None:
    payload = {
        "channel_names": {"0": "CT"},
        "labels": spec["labels"],
        "numTraining": n_training,
        "file_ending": ".nii.gz",
        "overwrite_image_reader_writer": "NibabelIOWithReorient",
    }
    (spec_root / "dataset.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def convert(key: str, args) -> tuple[list[dict], list[dict]]:
    spec = DATASETS[key]
    spec_root = raw_root() / spec["name"]
    if args.fresh and spec_root.exists():
        shutil.rmtree(spec_root)
    test_cases = read_test_cases()
    coverage: list[dict] = []
    skipped: list[dict] = []
    n_training = 0
    for case_id, ct_path, mask_dir in case_folders():
        masks = available_masks(mask_dir) if mask_dir.exists() else {}
        missing = [name for name in spec["required"] if name not in masks]
        if missing:
            skipped.append(
                {"dataset": key, "case_id": case_id, "reason": f"zorunlu maske yok: {missing}"}
            )
            continue
        try:
            reference = load(ct_path)
            volume, counts, notes = build_label_volume(spec, masks, reference, args.merged)
            is_test = case_id in test_cases
            if not args.dry_run:
                save_case(spec_root, case_id, reference, volume, reference, is_test)
            n_training += 0 if is_test else 1
            coverage.append(
                {
                    "dataset": key,
                    "case_id": case_id,
                    "split": "test" if is_test else "train",
                    **{f"voxels_{k}": v for k, v in counts.items()},
                    **{f"var_{k}": int(k in masks) for k in spec["order"] if k != "vessel_merged"},
                    "vessel_merged": int("vessel_merged" in masks),
                    "notes": "; ".join(notes),
                }
            )
        except _SkipCase as exc:
            skipped.append({"dataset": key, "case_id": case_id, "reason": str(exc)})
        except Exception as exc:  # bozuk dosya: vaka atlanır, hat durmaz
            skipped.append({"dataset": key, "case_id": case_id, "reason": f"okuma hatası: {exc}"})
    if not args.dry_run:
        spec_root.mkdir(parents=True, exist_ok=True)
        write_dataset_json(spec_root, spec, n_training)
        splits = ROOT / "docs" / "splits" / "splits_final.json"
        preprocessed = os.environ.get("nnUNet_preprocessed")
        if splits.exists() and preprocessed:
            target = Path(preprocessed) / spec["name"]
            target.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(splits, target / "splits_final.json")
    print(
        f"{spec['name']}: {n_training} eğitim, "
        f"{sum(c['split'] == 'test' for c in coverage)} test, {len(skipped)} atlandı"
    )
    return coverage, skipped


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r)) or ["case_id"]
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def keep_other_datasets(path: Path, keys: list[str]) -> list[dict]:
    """Önceki koşudan, bu koşuda işlenmeyen veri setlerinin satırları.

    101 ve 102 disk yüzünden sırayla çalıştırılır; ikinci koşu birincinin kaydını silmemeli.
    """
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [r for r in csv.DictReader(handle) if r.get("dataset") not in (None, "", *keys)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="nnU-Net veri setlerini kurar (101 ve 102).")
    parser.add_argument("--dataset", choices=["101", "102", "both"], default="both")
    parser.add_argument(
        "--merged",
        choices=["skip", "as-portal"],
        default="skip",
        help="vessel_merged olan vakalar: atla (varsayılan) veya portal etiketiyle kullan",
    )
    parser.add_argument("--fresh", action="store_true", help="hedef klasörü önce sil")
    parser.add_argument("--dry-run", action="store_true", help="dosya yazma, yalnızca denetle")
    args = parser.parse_args(argv)

    keys = ["101", "102"] if args.dataset == "both" else [args.dataset]
    coverage: list[dict] = []
    skipped: list[dict] = []
    for key in keys:
        case_rows, skip_rows = convert(key, args)
        coverage += case_rows
        skipped += skip_rows

    for name, rows in (("case_label_coverage.csv", coverage), ("skipped.csv", skipped)):
        merged = keep_other_datasets(OUT / name, keys) + rows
        write_csv(OUT / name, sorted(merged, key=lambda r: (r["dataset"], r["case_id"])))
    label_map = read_label_map()
    if not label_map:
        print("UYARI: docs/label_map.csv okunamadı (sınıf eşlemesi belgelenemedi)")
    if not coverage:
        print("Hiç vaka işlenmedi: data/nifti ve data/masks altını kontrol et")
        return 1
    print(
        "Sonraki adım: nnUNetv2_plan_and_preprocess -d "
        + " ".join(keys)
        + " --verify_dataset_integrity"
    )
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main())

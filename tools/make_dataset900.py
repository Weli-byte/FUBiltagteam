#!/usr/bin/env python3
"""Dataset900_Deneme kur.

Amaç eğitim değil: nnUNetv2_plan_and_preprocess -d 900 --verify_dataset_integrity
hattının dosya adı / etiket / dataset.json kurallarıyla çalıştığını görmek.

İki kaynak:
  --synthetic     10 küçük yapay NIfTI (bu ajan makinesinde varsayılan)
  --from-msd DIR  MSD Task03_Liver klasöründen ilk 10 eğitim vakası
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np


DATASET_NAME = "Dataset900_Deneme"
N_CASES = 10
SPACING_MM = (1.5, 1.5, 1.5)


def _raw_root() -> Path:
    raw = os_environ_raw()
    root = raw / DATASET_NAME
    (root / "imagesTr").mkdir(parents=True, exist_ok=True)
    (root / "labelsTr").mkdir(parents=True, exist_ok=True)
    return root


def os_environ_raw() -> Path:
    import os

    raw = os.environ.get("nnUNet_raw")
    if not raw:
        raise SystemExit("nnUNet_raw tanımlı değil. Önce tools/env_check.py çalıştır.")
    path = Path(raw)
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_dataset_json(root: Path, num_training: int) -> None:
    payload = {
        "channel_names": {"0": "CT"},
        "labels": {"background": 0, "liver": 1, "cancer": 2},
        "numTraining": num_training,
        "file_ending": ".nii.gz",
        "overwrite_image_reader_writer": "NibabelIOWithReorient",
    }
    (root / "dataset.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _affine_ras(spacing: tuple[float, float, float]) -> np.ndarray:
    sx, sy, sz = spacing
    aff = np.eye(4, dtype=np.float64)
    aff[0, 0] = sx
    aff[1, 1] = sy
    aff[2, 2] = sz
    return aff


def write_nifti(path: Path, array: np.ndarray, spacing: tuple[float, float, float]) -> None:
    import nibabel as nib

    img = nib.Nifti1Image(array, _affine_ras(spacing))
    hdr = img.header
    hdr.set_xyzt_units("mm")
    nib.save(img, str(path))


def make_synthetic_case(idx: int, size: int = 48) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(42 + idx)
    zz, yy, xx = np.ogrid[:size, :size, :size]
    cx = cy = cz = size / 2
    liver = ((xx - cx) ** 2 + (yy - cy) ** 2 + (zz - cz) ** 2) <= (size * 0.38) ** 2
    tumor = ((xx - (cx + 6)) ** 2 + (yy - cy) ** 2 + (zz - cz) ** 2) <= (size * 0.10) ** 2
    label = np.zeros((size, size, size), dtype=np.uint8)
    label[liver] = 1
    label[tumor] = 2
    image = rng.normal(40.0, 25.0, size=(size, size, size)).astype(np.float32)
    image[liver] = rng.normal(80.0, 20.0, size=int(liver.sum()))
    image[tumor] = rng.normal(30.0, 15.0, size=int(tumor.sum()))
    return image, label


def build_synthetic() -> Path:
    root = _raw_root()
    for i in range(N_CASES):
        case = f"DENEME_{i:03d}"
        image, label = make_synthetic_case(i)
        write_nifti(root / "imagesTr" / f"{case}_0000.nii.gz", image, SPACING_MM)
        write_nifti(root / "labelsTr" / f"{case}.nii.gz", label, SPACING_MM)
    write_dataset_json(root, N_CASES)
    return root


def _msd_training_pairs(msd_dir: Path) -> list[tuple[Path, Path]]:
    images = sorted((msd_dir / "imagesTr").glob("*.nii.gz"))
    # MSD: liver_0.nii.gz (etiketsiz kanal soneki yok)
    pairs: list[tuple[Path, Path]] = []
    for img in images:
        if img.name.startswith("._"):
            continue
        label = msd_dir / "labelsTr" / img.name
        if label.exists():
            pairs.append((img, label))
        if len(pairs) >= N_CASES:
            break
    return pairs


def build_from_msd(msd_dir: Path) -> Path:
    msd_dir = msd_dir.expanduser().resolve()
    if not (msd_dir / "imagesTr").is_dir():
        raise SystemExit(f"MSD imagesTr yok: {msd_dir}")
    pairs = _msd_training_pairs(msd_dir)
    if len(pairs) < N_CASES:
        raise SystemExit(f"Task03'te {N_CASES} etiketli vaka bulunamadı (bulunan {len(pairs)}).")
    root = _raw_root()
    for i, (img, label) in enumerate(pairs):
        case = f"LIVER_{i:03d}"
        shutil.copy2(img, root / "imagesTr" / f"{case}_0000.nii.gz")
        shutil.copy2(label, root / "labelsTr" / f"{case}.nii.gz")
    write_dataset_json(root, N_CASES)
    return root


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--synthetic", action="store_true")
    src.add_argument("--from-msd", type=Path, metavar="TASK03_DIR")
    args = parser.parse_args()
    root = build_synthetic() if args.synthetic else build_from_msd(args.from_msd)
    print(f"Yazıldı: {root}")
    print("Sonraki komut:")
    print("  nnUNetv2_plan_and_preprocess -d 900 --verify_dataset_integrity")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

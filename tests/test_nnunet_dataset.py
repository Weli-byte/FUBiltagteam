"""nnU-Net veri seti dönüştürücüsü testleri (küçük yapay NIfTI vakalarıyla).

Kontroller:
  * dosya adlandırma: CASE_0000.nii.gz (görüntü), CASE.nii.gz (etiket)
  * test vakaları imagesTs/labelsTs altına gider ve numTraining'e sayılmaz
  * etiket hacmi yalnızca dataset.json'daki sınıf numaralarını içerir
  * geometrisi uyuşmayan vaka atlanır ve nedeni skipped.csv'ye yazılır
  * vessel_merged olan vaka varsayılan olarak atlanır, bayrakla portal etiketine yazılır
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import make_nnunet_dataset as converter  # noqa: E402

SHAPE = (24, 20, 16)
SPACING = (0.8, 0.8, 1.5)


def affine():
    matrix = np.diag([*SPACING, 1.0])
    matrix[:3, 3] = [-60.0, -70.0, -40.0]
    return matrix


def ball(centre, radius):
    grid = np.indices(SHAPE, dtype=float)
    distance = sum((grid[i] - centre[i]) ** 2 for i in range(3))
    return (distance < radius * radius).astype(np.uint8)


def write_case(root: Path, case_id: str, masks: dict[str, np.ndarray], *, mask_affine=None):
    import nibabel as nib

    dataset = case_id.split("-")[0].lower()
    nifti_dir = root / "nifti" / dataset / case_id
    mask_dir = root / "masks" / dataset / case_id
    nifti_dir.mkdir(parents=True, exist_ok=True)
    mask_dir.mkdir(parents=True, exist_ok=True)
    ct = np.zeros(SHAPE, dtype=np.int16)
    nib.save(nib.Nifti1Image(ct, affine()), nifti_dir / "ct.nii.gz")
    for name, array in masks.items():
        nib.save(
            nib.Nifti1Image(array, mask_affine if mask_affine is not None else affine()),
            mask_dir / f"{name}.nii.gz",
        )


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.setattr(converter, "DATA", data)
    monkeypatch.setattr(converter, "OUT", tmp_path / "results")
    monkeypatch.setattr(converter, "TEST_LIST", tmp_path / "test_cases.txt")
    monkeypatch.setenv("nnUNet_raw", str(tmp_path / "raw"))
    monkeypatch.delenv("nnUNet_preprocessed", raising=False)
    liver = ball((12, 10, 8), 7)
    tumour = ball((14, 12, 9), 2)
    portal = ball((10, 8, 7), 2)
    hepatic = ball((15, 11, 10), 1.6)
    write_case(
        data,
        "CRLM-001",
        {"liver": liver, "tumor": tumour, "portal_vein": portal, "hepatic_vein": hepatic},
    )
    write_case(data, "CRLM-002", {"liver": liver, "portal_vein": portal})
    return tmp_path


def run_converter(argv):
    return converter.main(argv)


def read_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def test_dosya_adlari_ve_dataset_json(workspace):
    run_converter(["--dataset", "101"])
    root = workspace / "raw" / "Dataset101_LiverTumor"
    assert (root / "imagesTr" / "CRLM-001_0000.nii.gz").exists()
    assert (root / "labelsTr" / "CRLM-001.nii.gz").exists()
    payload = json.loads((root / "dataset.json").read_text(encoding="utf-8"))
    assert payload["labels"] == {"background": 0, "liver": 1, "tumor": 2}
    assert payload["numTraining"] == 2
    assert payload["file_ending"] == ".nii.gz"
    assert payload["channel_names"] == {"0": "CT"}


def test_etiket_hacmi_yalnizca_tanimli_siniflar(workspace):
    import nibabel as nib

    run_converter(["--dataset", "101"])
    label = workspace / "raw" / "Dataset101_LiverTumor" / "labelsTr" / "CRLM-001.nii.gz"
    values = np.unique(np.asanyarray(nib.load(label).dataobj))
    assert set(values.tolist()) <= {0, 1, 2}
    assert 2 in values, "tümör etiketi yazılmalı"
    only_liver = workspace / "raw" / "Dataset101_LiverTumor" / "labelsTr" / "CRLM-002.nii.gz"
    assert set(np.unique(np.asanyarray(nib.load(only_liver).dataobj)).tolist()) == {0, 1}


def test_test_vakasi_imagests_altina_gider(workspace):
    (workspace / "test_cases.txt").write_text("CRLM-002\n", encoding="utf-8")
    run_converter(["--dataset", "101"])
    root = workspace / "raw" / "Dataset101_LiverTumor"
    assert (root / "imagesTs" / "CRLM-002_0000.nii.gz").exists()
    assert (root / "labelsTs" / "CRLM-002.nii.gz").exists()
    assert not (root / "imagesTr" / "CRLM-002_0000.nii.gz").exists()
    payload = json.loads((root / "dataset.json").read_text(encoding="utf-8"))
    assert payload["numTraining"] == 1, "test vakası eğitim sayısına girmez"


def test_geometrisi_uyusmayan_vaka_atlanir(workspace):
    bad = affine()
    bad[0, 0] = 1.2  # farklı voksel aralığı
    write_case(workspace / "data", "CRLM-003", {"liver": ball((12, 10, 8), 7)}, mask_affine=bad)
    run_converter(["--dataset", "101"])
    rows = read_rows(workspace / "results" / "skipped.csv")
    assert any(r["case_id"] == "CRLM-003" and "geometri" in r["reason"] for r in rows), rows
    assert not (
        workspace / "raw" / "Dataset101_LiverTumor" / "labelsTr" / "CRLM-003.nii.gz"
    ).exists()


def test_zorunlu_maske_yoksa_atlanir(workspace):
    write_case(workspace / "data", "CRLM-004", {"tumor": ball((12, 10, 8), 3)})
    run_converter(["--dataset", "102"])
    rows = read_rows(workspace / "results" / "skipped.csv")
    assert any(r["case_id"] == "CRLM-004" and "zorunlu maske yok" in r["reason"] for r in rows)


def test_vessel_merged_varsayilan_atlanir_bayrakla_dahil(workspace):
    import nibabel as nib

    write_case(
        workspace / "data",
        "CRLM-005",
        {"vessel_merged": ball((10, 8, 7), 2), "portal_vein": ball((10, 8, 7), 2)},
    )
    run_converter(["--dataset", "102"])
    skipped = read_rows(workspace / "results" / "skipped.csv")
    assert any(r["case_id"] == "CRLM-005" and "vessel_merged" in r["reason"] for r in skipped)

    run_converter(["--dataset", "102", "--merged", "as-portal", "--fresh"])
    label = workspace / "raw" / "Dataset102_LiverVessel" / "labelsTr" / "CRLM-005.nii.gz"
    assert label.exists()
    values = set(np.unique(np.asanyarray(nib.load(label).dataobj)).tolist())
    assert values <= {0, 1}, "birleşik damar portal etiketiyle (1) yazılmalı"


def test_kapsam_tablosu_siniflari_listeler(workspace):
    run_converter(["--dataset", "both"])
    rows = read_rows(workspace / "results" / "case_label_coverage.csv")
    case = next(r for r in rows if r["case_id"] == "CRLM-001" and r["dataset"] == "101")
    assert case["var_liver"] == "1" and case["var_tumor"] == "1"
    assert int(case["voxels_liver"]) > 0
    clean = next(r for r in rows if r["case_id"] == "CRLM-002" and r["dataset"] == "101")
    assert clean["var_tumor"] == "0" and clean["voxels_tumor"] == "0"


def test_dry_run_dosya_yazmaz(workspace):
    run_converter(["--dataset", "101", "--dry-run"])
    assert not (workspace / "raw" / "Dataset101_LiverTumor" / "imagesTr").exists()
    assert read_rows(workspace / "results" / "case_label_coverage.csv")


def test_sirayla_kosu_onceki_kaydi_silmez(workspace):
    """101 sonra 102: skipped.csv ve kapsam tablosu iki veri setini de tutar, satır yinelenmez."""
    portal = ball((10, 8, 7), 2)
    write_case(workspace / "data", "CRLM-006", {"portal_vein": portal})  # 101'de atlanır
    write_case(workspace / "data", "CRLM-007", {"liver": ball((12, 10, 8), 7)})  # 102'de atlanır
    for key in ("101", "102", "102"):
        run_converter(["--dataset", key])
    skipped = read_rows(workspace / "results" / "skipped.csv")
    assert [(r["dataset"], r["case_id"]) for r in skipped] == [
        ("101", "CRLM-006"),
        ("102", "CRLM-007"),
    ]
    coverage = read_rows(workspace / "results" / "case_label_coverage.csv")
    assert {r["dataset"] for r in coverage} == {"101", "102"}
    assert len(coverage) == 6

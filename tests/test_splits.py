"""Bölme planı testleri: test seti sabit, hasta düzeyinde, sızıntısız."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import make_splits  # noqa: E402

CASES = [f"CRLM-{i:03d}" for i in range(1, 198)] + [f"IRCAD-{i:02d}" for i in range(1, 21)]


def test_test_seti_ircad_tamami_ve_30_crlm():
    test = make_splits.choose_test(CASES)
    assert sum(c.startswith("IRCAD-") for c in test) == 20, "IRCAD'ın 20 vakası da testte"
    assert sum(c.startswith("CRLM-") for c in test) == 30
    assert len(set(test)) == 50


def test_test_seti_tohumla_ayni_kalir():
    """Test listesi sabittir: aynı tohum her zaman aynı 30 CRLM vakasını verir."""
    assert make_splits.choose_test(CASES, seed=42) == make_splits.choose_test(CASES, seed=42)
    assert make_splits.choose_test(CASES, seed=42) != make_splits.choose_test(CASES, seed=7)


def test_katlamalar_test_setini_icermez():
    test = make_splits.choose_test(CASES)
    train_pool = sorted(set(CASES) - set(test))
    folds = make_splits.make_folds(train_pool, folds=5)
    assert len(folds) == 5
    for fold in folds:
        assert not set(fold["train"]) & set(test), "test vakası eğitime sızdı"
        assert not set(fold["val"]) & set(test), "test vakası doğrulamaya sızdı"
        assert not set(fold["train"]) & set(fold["val"]), "aynı vaka hem eğitimde hem doğrulamada"
        assert sorted(fold["train"] + fold["val"]) == train_pool


def test_her_vaka_bir_kez_dogrulamada():
    train_pool = sorted(set(CASES) - set(make_splits.choose_test(CASES)))
    folds = make_splits.make_folds(train_pool, folds=5)
    seen = [case for fold in folds for case in fold["val"]]
    assert sorted(seen) == train_pool, "her vaka tam olarak bir kez doğrulamada olmalı"
    sizes = [len(fold["val"]) for fold in folds]
    assert max(sizes) - min(sizes) <= 1, sizes


def test_hasta_duzeyinde_bolme():
    """Aynı hastanın iki görüntüsü farklı kümelere düşmez."""
    cases = ["CRLM-001", "CRLM-001b", "CRLM-002", "CRLM-003", "CRLM-004", "CRLM-005"]
    original = make_splits.patient_of
    make_splits.patient_of = lambda case: case.rstrip("b")  # aynı hastanın iki taraması
    try:
        folds = make_splits.make_folds(cases, folds=2, seed=1)
    finally:
        make_splits.patient_of = original
    for fold in folds:
        both = {"CRLM-001", "CRLM-001b"}
        assert both <= set(fold["train"]) or both <= set(fold["val"]), fold


def test_yetersiz_crlm_hata_verir():
    with pytest.raises(SystemExit):
        make_splits.choose_test(["CRLM-001", "IRCAD-01"])


def test_dosyalar_yazilir(tmp_path, monkeypatch):
    monkeypatch.setattr(make_splits, "SPLITS", tmp_path / "splits")
    test = make_splits.choose_test(CASES)
    train_pool = sorted(set(CASES) - set(test))
    folds = make_splits.make_folds(train_pool, folds=5)
    make_splits.write_outputs(CASES, test, folds, seed=42)
    lines = (tmp_path / "splits" / "test_cases.txt").read_text(encoding="utf-8").split()
    assert sorted(lines) == sorted(test)
    saved = json.loads((tmp_path / "splits" / "splits_final.json").read_text(encoding="utf-8"))
    assert len(saved) == 5 and set(saved[0]) == {"train", "val"}
    assert "Test ile eğitim kesişimi: 0" in (tmp_path / "splits" / "bolme_ozeti.md").read_text(
        encoding="utf-8"
    )


def test_portal_maskesi_olmayan_ircad_da_kesfedilir(tmp_path, monkeypatch):
    """IRCAD maskesi eksik olsa da test listesine girmeli; yoksa Dataset101 eğitimine sızar."""
    monkeypatch.setattr(make_splits, "DATA", tmp_path)
    for case, name in (
        ("ircad/IRCAD-07", "liver"),
        ("crlm/CRLM-001", "portal_vein"),
        ("crlm/CRLM-002", "liver"),
    ):
        folder = tmp_path / "masks" / case
        folder.mkdir(parents=True)
        (folder / f"{name}.nii.gz").touch()
    assert make_splits.discover_cases() == ["CRLM-001", "IRCAD-07"]

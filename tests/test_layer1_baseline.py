"""Katman 1 taban modeli testleri (yapay tablo; gerçek hasta verisi yok).

Kontroller:
  * sızıntı kuralı: hedef ve yasak sütunlar girdi listesine giremez
  * dönüşüm yalnızca eğitim katından öğrenilir (medyan, ölçekleyici, one-hot)
  * tabakalı katlamalar: her kat hem pozitif hem negatif içerir, vakalar bir kez kullanılır
  * AUROC ve Brier bilinen örneklerde doğru
  * sinyal varsa lojistik regresyon genel ortalamayı AUROC'ta geçer
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.layer1.baseline import (  # noqa: E402
    auroc,
    brier,
    evaluate_organ,
    feature_columns,
    fit_design,
    read_table,
    run,
    stratified_folds,
    target_columns,
)
from tools.run_layer1_baseline import write_synthetic  # noqa: E402


@pytest.fixture(scope="module")
def table(tmp_path_factory):
    path = tmp_path_factory.mktemp("layer1") / "msk_crc_yapay.csv"
    write_synthetic(path, 400)
    return path


def test_sizinti_kurali_hedefleri_disarida_birakir(table):
    rows = read_table(table)
    used, dropped = feature_columns(rows)
    assert "wgd" not in used, "WGD klinik tabloda yok; girdi olamaz"
    assert not any(c.startswith("met_") for c in used), "hedef sütunu girdi olamaz"
    assert "patient_id" not in used
    assert any(item.startswith("met_liver") for item in dropped)
    assert set(used) >= {"age", "tmb", "msi_score", "fga", "primary_site", "KRAS"}
    assert target_columns(rows)[:1] == ["met_bowel"] or target_columns(rows)


def test_donusum_yalnizca_egitim_katindan(table):
    """Medyan ve ölçekleyici eğitim satırlarından gelir; doğrulama katı etkilemez."""
    rows = read_table(table)
    train, val = rows[:200], rows[200:]
    design = fit_design(train)
    ages = [float(r["age"]) for r in train]
    assert math.isclose(design.medians["age"], float(np.median(ages)))
    matrix = design.transform(train)
    assert abs(matrix.mean(axis=0)).max() < 1e-9  # eğitimde ortalama 0
    assert design.transform(val).shape[1] == matrix.shape[1]
    assert "age_eksik" in design.names and "kras_eksik" in design.names


def test_eksik_deger_gostergesi():
    rows = [
        {
            "age": "60",
            "tmb": "5",
            "msi_score": "1",
            "fga": "0.2",
            "primary_site": "colon",
            "msi_status": "MSS",
            "KRAS": "1",
            "BRAF": "0",
            "TP53": "1",
            "APC": "1",
            "SMAD4": "0",
            "PIK3CA": "0",
        },
        {
            "age": None,
            "tmb": "7",
            "msi_score": "2",
            "fga": "0.3",
            "primary_site": "rectum",
            "msi_status": "MSS",
            "KRAS": "0",
            "BRAF": "0",
            "TP53": "0",
            "APC": "1",
            "SMAD4": "0",
            "PIK3CA": "1",
        },
    ]
    design = fit_design(rows)
    matrix = design.transform(rows)
    flag = design.names.index("age_eksik")
    assert matrix[0, flag] != matrix[1, flag], "eksik gösterge sütunu ayırt etmeli"


def test_tabakali_katlamalar():
    labels = np.array([1] * 40 + [0] * 160)
    folds = stratified_folds(labels, folds=5, seed=42)
    assert len(folds) == 5
    assert sorted(np.concatenate(folds)) == list(range(200)), "her vaka tam bir katta"
    for fold in folds:
        assert 0 < labels[fold].sum() < len(fold), "her katta iki sınıf da olmalı"
    assert [f.tolist() for f in folds] == [
        f.tolist() for f in stratified_folds(labels, folds=5, seed=42)
    ], "aynı tohum aynı bölme"


def test_auroc_ve_brier_bilinen_degerler():
    y = np.array([0, 0, 1, 1])
    assert auroc(y, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert auroc(y, np.array([0.9, 0.8, 0.2, 0.1])) == 0.0
    assert auroc(y, np.array([0.5, 0.5, 0.5, 0.5])) == 0.5  # eşitlik = şans
    assert math.isnan(auroc(np.array([1, 1]), np.array([0.3, 0.7])))
    assert math.isclose(brier(y, np.array([0.0, 0.0, 1.0, 1.0])), 0.0)
    assert math.isclose(brier(y, np.full(4, 0.5)), 0.25)


def test_genel_ortalama_modeli_sans_duzeyinde(table):
    rows = read_table(table)
    results = evaluate_organ(rows, "met_liver", folds=5, seed=42)
    baseline = [r for r in results if r["model"] == "genel_ortalama"]
    assert len(baseline) == 5
    for row in baseline:
        assert math.isnan(row["auroc"]) or abs(row["auroc"] - 0.5) < 1e-9
        assert 0.0 <= row["brier"] <= 1.0


def test_sinyal_varsa_lojistik_sansi_gecer(table):
    """Yapay tabloda met_liver KRAS/TMB/primer yere bağlıdır; model bunu yakalamalı."""
    rows = read_table(table)
    results = evaluate_organ(rows, "met_liver", folds=5, seed=42)
    values = [r["auroc"] for r in results if r["model"] == "lojistik"]
    assert np.mean(values) > 0.55, values


def test_tek_sinifli_organ_atlanir(table):
    rows = read_table(table)
    for row in rows:
        row["met_sabit"] = "0"
    results = evaluate_organ(rows, "met_sabit", folds=5, seed=42)
    assert results[0]["model"] == "atlandi"


def test_run_ciktisi_ve_ortalama_satirlari(table):
    results, info = run(table, folds=5, seed=42, organs=["met_liver", "met_lung"])
    assert info["n_patients"] == 400
    assert info["folds"] == 5 and info["seed"] == 42
    means = [r for r in results if r["fold"] == -1]
    assert {(r["organ"], r["model"]) for r in means} == {
        ("met_liver", "genel_ortalama"),
        ("met_liver", "lojistik"),
        ("met_lung", "genel_ortalama"),
        ("met_lung", "lojistik"),
    }
    assert all(0.0 <= r["brier"] <= 1.0 for r in means)


def test_yapay_tablo_gercek_veri_degil(table):
    """Yapay tabloda hasta kimlikleri SYN- ile başlar (kurallar.md §1)."""
    with table.open(encoding="utf-8-sig", newline="") as handle:
        ids = [row["patient_id"] for row in csv.DictReader(handle)]
    assert all(i.startswith("SYN-") for i in ids)

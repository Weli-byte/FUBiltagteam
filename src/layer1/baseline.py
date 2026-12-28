"""Katman 1 taban modelleri: genel ortalama ve lojistik regresyon (Sprint 2, Kübra).

Araştırma prototipi — klinik karar aracı değildir.

Girdi: İdil'in `results/msk_crc.csv` tablosu (hasta düzeyinde, MSK-MET kolorektal alt küme).
Hedef: organ başına "herhangi bir zamanda metastaz var/yok"
(Yol B, zamansız — `docs/layer1_karar.md`).

Kurallar:
  * Çapraz doğrulama hasta düzeyinde, tabakalı, 5 katlı, tohum 42.
  * Ölçekleyici, medyan doldurma ve one-hot **yalnızca eğitim katından** öğrenilir (sızıntı yok).
  * Girdiler yalnızca primer örnekten gelen genomik sütunlardır (`docs/layer1_ozellikler.md`).
    Metastatik örneğe ait sütunlar ve hedef sütunları girdi listesinden çıkarılır ve raporlanır.
  * "Genel ortalama" modeli, kişiye özel modelin geçmesi gereken referanstır (RS2).
"""

from __future__ import annotations

import csv
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

SEED = 42
FOLDS = 5
TARGET_PREFIX = "met_"

NUMERIC = ("age", "tmb", "msi_score", "fga")
CATEGORICAL = ("primary_site", "msi_status")
BINARY = ("KRAS", "BRAF", "TP53", "APC", "SMAD4", "PIK3CA")

# Girdi olamaz (sızıntı veya hedef). Gerekçeler docs/layer1_ozellikler.md içinde.
EXCLUDED: dict[str, str] = {
    "patient_id": "kimlik",
    "wgd": "klinik tabloda yok (İdil: 2357/2357 eksik)",
    "sample_type": "örnek türü; genomik sütunlar zaten yalnızca primer örnekten",
    "metastatic_site": "metastatik örneğin biyopsi yeri — tahmin anında bilinmez",
    "age_at_evidence_of_mets": "ilk metastaz yaşı — olay sonrası",
    "os_months": "sağkalım — olay sonrası",
    "os_status": "sağkalım — olay sonrası",
    "age_at_death": "olay sonrası",
}
MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none", "[not available]"}


# --------------------------------------------------------------------------- veri


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip().lower() in MISSING_TOKENS)


def read_table(path: Path) -> list[dict[str, Any]]:
    """msk_crc.csv dosyasını okur; eksik belirteçleri None'a çevirir."""
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        rows = [
            {k: (None if _is_missing(v) else v) for k, v in row.items()}
            for row in csv.DictReader(handle)
        ]
    if not rows:
        raise ValueError(f"{path}: tablo boş")
    return rows


def target_columns(rows: Sequence[dict[str, Any]]) -> list[str]:
    return sorted(k for k in rows[0] if k.startswith(TARGET_PREFIX))


def feature_columns(rows: Sequence[dict[str, Any]]) -> tuple[list[str], list[str]]:
    """(kullanılan girdiler, hariç tutulanlar ve gerekçeleri) — sızıntı denetimi için."""
    present = list(rows[0])
    used = [c for c in (*NUMERIC, *CATEGORICAL, *BINARY) if c in present]
    dropped = [
        f"{c} ({EXCLUDED.get(c, 'hedef sütunu' if c.startswith(TARGET_PREFIX) else 'liste dışı')})"
        for c in present
        if c not in used
    ]
    return used, dropped


def _number(value: Any) -> float:
    return float("nan") if value is None else float(value)


# --------------------------------------------------------------------------- tasarım matrisi


@dataclass
class Design:
    """Eğitim katından öğrenilmiş dönüşüm: medyan doldurma + one-hot + standardizasyon."""

    names: list[str]
    medians: dict[str, float]
    levels: dict[str, list[str]]
    mean: np.ndarray
    scale: np.ndarray

    def transform(self, rows: Sequence[dict[str, Any]]) -> np.ndarray:
        raw = _raw_matrix(rows, self.medians, self.levels)
        return (raw - self.mean) / self.scale


def _raw_matrix(
    rows: Sequence[dict[str, Any]], medians: dict[str, float], levels: dict[str, list[str]]
) -> np.ndarray:
    columns: list[np.ndarray] = []
    for name in medians:
        values = np.array([_number(r.get(name)) for r in rows])
        missing = np.isnan(values)
        values = np.where(missing, medians[name], values)
        columns.append(values)
        columns.append(missing.astype(float))  # "eksik" göstergesi
    for name, options in levels.items():
        for option in options:
            columns.append(np.array([1.0 if (r.get(name) or "") == option else 0.0 for r in rows]))
    for name in BINARY:
        if name in rows[0]:
            values = np.array([_number(r.get(name)) for r in rows])
            missing = np.isnan(values)
            columns.append(np.where(missing, 0.0, values))
            columns.append(missing.astype(float))
    return np.column_stack(columns) if columns else np.zeros((len(rows), 0))


def fit_design(rows: Sequence[dict[str, Any]]) -> Design:
    """Dönüşümü **yalnızca** verilen (eğitim) satırlarından öğrenir."""
    medians: dict[str, float] = {}
    for name in NUMERIC:
        if name not in rows[0]:
            continue
        values = np.array([_number(r.get(name)) for r in rows])
        finite = values[~np.isnan(values)]
        medians[name] = float(np.median(finite)) if finite.size else 0.0
    levels = {
        name: sorted({(r.get(name) or "eksik") for r in rows})
        for name in CATEGORICAL
        if name in rows[0]
    }
    names: list[str] = []
    for name in medians:
        names += [name, f"{name}_eksik"]
    for name, options in levels.items():
        names += [f"{name}_{option}" for option in options]
    for name in BINARY:
        if name in rows[0]:
            names += [name.lower(), f"{name.lower()}_eksik"]
    raw = _raw_matrix(rows, medians, levels)
    mean = raw.mean(axis=0)
    scale = raw.std(axis=0)
    scale[scale < 1e-12] = 1.0  # sabit sütun: ölçekleme yok
    return Design(names=names, medians=medians, levels=levels, mean=mean, scale=scale)


# --------------------------------------------------------------------------- katlamalar


def stratified_folds(labels: np.ndarray, folds: int = FOLDS, seed: int = SEED) -> list[np.ndarray]:
    """Hasta düzeyinde tabakalı katlama indeksleri (her katta pozitif oranı korunur)."""
    rng = np.random.default_rng(seed)
    buckets: list[list[int]] = [[] for _ in range(folds)]
    for value in (0, 1):
        idx = np.flatnonzero(labels == value)
        rng.shuffle(idx)
        for position, item in enumerate(idx):
            buckets[position % folds].append(int(item))
    return [np.array(sorted(b), dtype=int) for b in buckets]


# --------------------------------------------------------------------------- ölçütler


def auroc(y_true: np.ndarray, p: np.ndarray) -> float:
    """AUROC (eşitlikli sıralar için ortalama rütbe). Tek sınıf varsa nan."""
    positives = int(y_true.sum())
    negatives = int(len(y_true) - positives)
    if positives == 0 or negatives == 0:
        return float("nan")
    order = np.argsort(p, kind="mergesort")
    ranks = np.empty(len(p), dtype=float)
    sorted_p = p[order]
    i = 0
    while i < len(p):
        j = i
        while j + 1 < len(p) and sorted_p[j + 1] == sorted_p[i]:
            j += 1
        ranks[order[i : j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    rank_sum = ranks[y_true == 1].sum() - positives * (positives + 1) / 2
    return float(rank_sum / (positives * negatives))


def brier(y_true: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean((p - y_true) ** 2))


# --------------------------------------------------------------------------- modeller


def logistic_fit(x: np.ndarray, y: np.ndarray, *, seed: int = SEED):
    from sklearn.linear_model import LogisticRegression

    model = LogisticRegression(max_iter=2000, random_state=seed)
    model.fit(x, y)
    return model


def evaluate_organ(
    rows: Sequence[dict[str, Any]],
    organ: str,
    *,
    folds: int = FOLDS,
    seed: int = SEED,
) -> list[dict[str, Any]]:
    """Bir organ için kat kat genel ortalama ve lojistik regresyon sonuçları."""
    usable = [r for r in rows if r.get(organ) is not None]
    labels = np.array([int(float(r[organ])) for r in usable])
    results: list[dict[str, Any]] = []
    if len(usable) < folds * 2 or labels.sum() == 0 or labels.sum() == len(labels):
        return [
            {
                "organ": organ,
                "model": "atlandi",
                "fold": -1,
                "n_train": 0,
                "n_val": len(usable),
                "n_pos_val": int(labels.sum()) if len(labels) else 0,
                "auroc": float("nan"),
                "brier": float("nan"),
                "note": "yetersiz veri veya tek sınıf",
            }
        ]
    for fold, val_idx in enumerate(stratified_folds(labels, folds, seed)):
        mask = np.zeros(len(usable), dtype=bool)
        mask[val_idx] = True
        train_rows = [r for r, m in zip(usable, mask, strict=True) if not m]
        val_rows = [r for r, m in zip(usable, mask, strict=True) if m]
        y_train, y_val = labels[~mask], labels[mask]
        prevalence = float(y_train.mean())
        results.append(
            {
                "organ": organ,
                "model": "genel_ortalama",
                "fold": fold,
                "n_train": len(train_rows),
                "n_val": len(val_rows),
                "n_pos_val": int(y_val.sum()),
                "auroc": auroc(y_val, np.full(len(y_val), prevalence)),
                "brier": brier(y_val, np.full(len(y_val), prevalence)),
                "note": f"egitim orani {prevalence:.4f}",
            }
        )
        design = fit_design(train_rows)  # dönüşüm yalnızca eğitim katından
        model = logistic_fit(design.transform(train_rows), y_train, seed=seed)
        p_val = model.predict_proba(design.transform(val_rows))[:, 1]
        results.append(
            {
                "organ": organ,
                "model": "lojistik",
                "fold": fold,
                "n_train": len(train_rows),
                "n_val": len(val_rows),
                "n_pos_val": int(y_val.sum()),
                "auroc": auroc(y_val, p_val),
                "brier": brier(y_val, p_val),
                "note": f"{len(design.names)} ozellik",
            }
        )
    return results


def mean_rows(results: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Organ × model için kat ortalaması (fold = -1 satırı)."""
    out: list[dict[str, Any]] = []
    keys = sorted({(r["organ"], r["model"]) for r in results if r["fold"] >= 0})
    for organ, model in keys:
        group = [r for r in results if r["organ"] == organ and r["model"] == model]
        values = [r["auroc"] for r in group if not math.isnan(r["auroc"])]
        out.append(
            {
                "organ": organ,
                "model": model,
                "fold": -1,
                "n_train": int(np.mean([r["n_train"] for r in group])),
                "n_val": int(np.sum([r["n_val"] for r in group])),
                "n_pos_val": int(np.sum([r["n_pos_val"] for r in group])),
                "auroc": float(np.mean(values)) if values else float("nan"),
                "brier": float(np.mean([r["brier"] for r in group])),
                "note": "kat ortalamasi",
            }
        )
    return out


def run(
    table: Path,
    *,
    folds: int = FOLDS,
    seed: int = SEED,
    organs: Sequence[str] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Tüm organlar için taban modelleri. (satırlar, özet bilgisi) döner."""
    rows = read_table(table)
    used, dropped = feature_columns(rows)
    targets = list(organs) if organs else target_columns(rows)
    if not targets:
        raise ValueError(f"{table}: 'met_' ile başlayan hedef sütunu yok")
    results: list[dict[str, Any]] = []
    for organ in targets:
        results += evaluate_organ(rows, organ, folds=folds, seed=seed)
    results += mean_rows(results)
    info = {
        "n_patients": len(rows),
        "features_used": used,
        "features_dropped": dropped,
        "targets": targets,
        "folds": folds,
        "seed": seed,
    }
    return results, info

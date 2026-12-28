#!/usr/bin/env python3
"""Hasta düzeyinde bölme planı: test listesi ve 5 katlı eğitim/doğrulama bölmesi.

Araştırma prototipi — klinik karar aracı değildir.

Plan (Sprint 2, madde 2):
  * Test seti = IRCAD'ın 20 vakasının tamamı + CRLM'den rastgele 30 vaka (`random.seed(42)`).
  * Test vakaları **hiçbir zaman** eğitime girmez ve liste sonradan değiştirilmez.
  * Bölme hasta düzeyindedir: aynı hastanın iki görüntüsü farklı kümelere düşmez
    (CRLM ve IRCAD'da vaka = hasta; bu kural yeni veri setinde de korunur).
  * `splits_final.json` depoya konur, böylece nnU-Net'in katlamaları yeniden üretilebilir.

Çıktı (git'e girsin diye `docs/splits/` altında):
    docs/splits/test_cases.txt
    docs/splits/splits_final.json
    docs/splits/bolme_ozeti.md

Kullanım:
    python tools/make_splits.py                 # data/masks altındaki vakalardan üretir
    python tools/make_splits.py --cases-file liste.txt
    python tools/make_splits.py --folds 5 --seed 42
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SPLITS = ROOT / "docs" / "splits"
N_CRLM_TEST = 30
SEED = 42
FOLDS = 5


def patient_of(case_id: str) -> str:
    """Vaka kimliğinden hasta kimliği. CRLM ve IRCAD'da vaka başına bir hasta vardır."""
    return case_id


def discover_cases() -> list[str]:
    """data/masks altındaki vaka kimlikleri: portal ven maskesi olanlar + IRCAD'ın tamamı.

    IRCAD maskesi eksik olsa bile listeye girer; yoksa test listesinin dışında kalır ve
    make_nnunet_dataset.py onu Dataset101 eğitimine koyar (test sızıntısı).
    """
    found = {
        folder.name
        for folder in (DATA / "masks").glob("*/*")
        if folder.is_dir()
        and (folder.name.startswith("IRCAD-") or (folder / "portal_vein.nii.gz").exists())
    }
    return sorted(found)


def choose_test(cases: list[str], seed: int = SEED, n_crlm: int = N_CRLM_TEST) -> list[str]:
    """IRCAD'ın tamamı + tohumlu rastgele `n_crlm` CRLM vakası."""
    ircad = sorted(c for c in cases if c.startswith("IRCAD-"))
    crlm = sorted(c for c in cases if c.startswith("CRLM-"))
    if len(crlm) < n_crlm:
        raise SystemExit(f"CRLM vakası yetersiz: {len(crlm)} < {n_crlm}")
    rng = random.Random(seed)
    return sorted(ircad + rng.sample(crlm, n_crlm))


def make_folds(train_cases: list[str], folds: int = FOLDS, seed: int = SEED) -> list[dict]:
    """Hasta düzeyinde `folds` katlı bölme (nnU-Net `splits_final.json` biçimi)."""
    patients = sorted({patient_of(c) for c in train_cases})
    rng = random.Random(seed)
    shuffled = patients[:]
    rng.shuffle(shuffled)
    buckets: list[list[str]] = [[] for _ in range(folds)]
    for i, patient in enumerate(shuffled):
        buckets[i % folds].append(patient)
    by_patient: dict[str, list[str]] = {}
    for case in sorted(train_cases):
        by_patient.setdefault(patient_of(case), []).append(case)
    out = []
    for fold in range(folds):
        val_patients = set(buckets[fold])
        val = sorted(c for p in val_patients for c in by_patient[p])
        train = sorted(c for p, group in by_patient.items() if p not in val_patients for c in group)
        out.append({"train": train, "val": val})
    return out


def write_outputs(cases: list[str], test: list[str], splits: list[dict], seed: int) -> None:
    SPLITS.mkdir(parents=True, exist_ok=True)
    train_cases = sorted(set(cases) - set(test))
    (SPLITS / "test_cases.txt").write_text("\n".join(test) + "\n", encoding="utf-8")
    (SPLITS / "splits_final.json").write_text(
        json.dumps(splits, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    per_fold = "\n".join(
        f"| {i} | {len(s['train'])} | {len(s['val'])} |" for i, s in enumerate(splits)
    )
    overlap = sorted(set(test) & {c for s in splits for c in s["train"] + s["val"]})
    (SPLITS / "bolme_ozeti.md").write_text(
        "# Bölme planı (Sprint 2, Kübra)\n\n"
        "Araştırma prototipi — klinik karar aracı değildir.\n\n"
        f"Tohum {seed}. Bölme hasta düzeyindedir; test listesi sabittir ve değiştirilmez.\n\n"
        f"- Toplam vaka: {len(cases)}\n"
        f"- Test (eğitime hiç girmez): {len(test)} "
        f"(IRCAD {sum(c.startswith('IRCAD-') for c in test)} + "
        f"CRLM {sum(c.startswith('CRLM-') for c in test)})\n"
        f"- Eğitim + doğrulama havuzu: {len(train_cases)}\n"
        f"- Test ile eğitim kesişimi: {len(overlap)} (0 olmalı)\n\n"
        "| Kat | Eğitim | Doğrulama |\n|---:|---:|---:|\n" + per_fold + "\n\n"
        "Dosyalar: `test_cases.txt` (test vakaları), `splits_final.json` "
        "(nnU-Net katlamaları; `nnUNet_preprocessed/<Dataset>/` altına kopyalanır).\n",
        encoding="utf-8",
    )
    if overlap:
        raise SystemExit(f"Test vakaları eğitim bölmesine sızdı: {overlap[:5]}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hasta düzeyinde test listesi ve katlamalar.")
    parser.add_argument("--cases-file", type=Path, help="Satır başına bir vaka kimliği")
    parser.add_argument("--folds", type=int, default=FOLDS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--n-crlm-test", type=int, default=N_CRLM_TEST)
    args = parser.parse_args(argv)

    if args.cases_file:
        cases = sorted(
            {line.strip() for line in args.cases_file.read_text(encoding="utf-8").splitlines()}
            - {""}
        )
    else:
        cases = discover_cases()
    if not cases:
        raise SystemExit("Vaka bulunamadı: data/masks altını kontrol et veya --cases-file ver")

    test = choose_test(cases, args.seed, args.n_crlm_test)
    train_cases = sorted(set(cases) - set(test))
    splits = make_folds(train_cases, args.folds, args.seed)
    write_outputs(cases, test, splits, args.seed)
    print(
        f"{len(cases)} vaka: {len(test)} test, {len(train_cases)} eğitim havuzu, "
        f"{args.folds} kat → docs/splits/"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

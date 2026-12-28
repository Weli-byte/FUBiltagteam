#!/usr/bin/env python3
"""Katman 1 taban modellerini çalıştırır ve raporlar (Sprint 2, Kübra).

Araştırma prototipi — klinik karar aracı değildir.

Girdi : results/msk_crc.csv (İdil'in Sprint 2 teslimi; hasta düzeyinde kolorektal alt küme)
Çıktı : results/layer1_taban.csv ve docs/layer1_taban_rapor.md

Kullanım:
    python tools/run_layer1_baseline.py
    python tools/run_layer1_baseline.py --table results/msk_crc.csv --folds 5 --seed 42
    python tools/run_layer1_baseline.py --synthetic 400   # veri yokken hattı dene (YAPAY)
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.layer1.baseline import FOLDS, SEED, run  # noqa: E402

OUT = ROOT / "results"
FIELDS = ["organ", "model", "fold", "n_train", "n_val", "n_pos_val", "auroc", "brier", "note"]
REPORT = ROOT / "docs" / "layer1_taban_rapor.md"
ORGANS = (
    "met_liver",
    "met_lung",
    "met_peritoneum",
    "met_distant_lymph_node",
    "met_bowel",
    "met_bone",
)


def write_synthetic(path: Path, n: int, seed: int = SEED) -> None:
    """Hattı denemek için YAPAY tablo üretir (gerçek hasta verisi değildir)."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        age = float(np.clip(rng.normal(57, 12), 20, 95))
        rectum = rng.random() < 0.3
        msi_score = float(abs(rng.normal(2, 4)))
        tmb = float(abs(rng.normal(9, 7)))
        kras = int(rng.random() < 0.45)
        braf = int(rng.random() < 0.1)
        logit = -0.4 + 0.9 * kras + 0.5 * (tmb > 12) - 0.6 * rectum + 0.01 * (age - 57)
        p_liver = 1 / (1 + math.exp(-logit))
        rows.append(
            {
                "patient_id": f"SYN-{i:05d}",
                "age": round(age, 1),
                "primary_site": "rectum" if rectum else "colon",
                "tmb": round(tmb, 2),
                "msi_score": round(msi_score, 2),
                "msi_status": "MSI-H" if msi_score >= 10 else "MSS",
                "fga": round(float(rng.uniform(0, 0.6)), 3),
                "wgd": "",
                "KRAS": kras,
                "BRAF": braf,
                "TP53": int(rng.random() < 0.7),
                "APC": int(rng.random() < 0.72),
                "SMAD4": int(rng.random() < 0.14),
                "PIK3CA": int(rng.random() < 0.2),
                "met_liver": int(rng.random() < p_liver),
                "met_lung": int(rng.random() < 0.3 + 0.1 * rectum),
                "met_peritoneum": int(rng.random() < 0.25),
            }
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summary_lines(results: list[dict], info: dict, synthetic: bool) -> str:
    means = {(r["organ"], r["model"]): r for r in results if r["fold"] == -1}
    organs = sorted({organ for organ, _ in means})
    better = []
    table = []
    for organ in organs:
        lr = means.get((organ, "lojistik"))
        base = means.get((organ, "genel_ortalama"))
        if not lr or not base:
            table.append(f"| {organ} | — | — | — | — | atlandı |")
            continue
        wins = (
            (lr["auroc"] > 0.5 and lr["brier"] <= base["brier"])
            if not math.isnan(lr["auroc"])
            else False
        )
        if wins:
            better.append(organ)
        table.append(
            f"| {organ} | {lr['n_pos_val']}/{lr['n_val']} | {lr['auroc']:.3f} | "
            f"{lr['brier']:.4f} | {base['brier']:.4f} | {'evet' if wins else 'hayır'} |"
        )
    head = (
        "# Katman 1 taban modelleri (Sprint 2, Kübra)\n\n"
        "Araştırma prototipi — klinik karar aracı değildir.\n\n"
    )
    if synthetic:
        head += (
            "> **YAPAY VERİ.** Bu rapor `--synthetic` ile üretilmiş sahte tabloya aittir; "
            "yalnızca hattın çalıştığını gösterir. Gerçek sonuçlar `results/msk_crc.csv` "
            "ile yeniden üretilir.\n\n"
        )
    return (
        head + f"Tarih: {datetime.now(UTC).date().isoformat()} · Hasta: {info['n_patients']} · "
        f"{info['folds']} katlı tabakalı CV, tohum {info['seed']} · Yol B (zamansız)\n\n"
        "## Sonuçlar (kat ortalaması)\n\n"
        "| Organ | Pozitif/değerlendirilen | AUROC (lojistik) | Brier (lojistik) | "
        "Brier (genel ortalama) | Lojistik daha iyi mi |\n|---|---:|---:|---:|---:|---|\n"
        + "\n".join(table)
        + "\n\n## On satırlık özet\n\n"
        f"1. Tabloda {info['n_patients']} hasta, {len(info['targets'])} organ hedefi var.\n"
        "2. Hedef: organ başına 'herhangi bir zamanda metastaz' "
        "(zaman verisi yok, `timed: false`).\n"
        "3. Karşılaştırma ölçütü, her organda eğitim katındaki metastaz oranıdır "
        "(genel ortalama modeli).\n"
        "4. Genel ortalama modelinin AUROC'u tanım gereği 0,5'tir; ayırt etme gücü yoktur.\n"
        f"5. Lojistik regresyon {len(better)} organda Brier'i düşürdü: "
        f"{', '.join(better) if better else 'hiçbiri'}.\n"
        "6. Ölçekleyici, medyan doldurma ve one-hot yalnızca eğitim katından öğrenildi.\n"
        "7. Girdiler yalnızca primer örnek genomiğinden; metastatik örnek sütunları hariç.\n"
        f"8. Hariç tutulan sütunlar: {', '.join(info['features_dropped']) or 'yok'}.\n"
        f"9. Kullanılan girdiler: {', '.join(info['features_used'])}.\n"
        "10. Hedefi eksik olan hastalar o organın analizinden çıkarıldı "
        "(İdil: uzak metastaz kaydı çözülemeyen hastalar).\n\n"
        "Ham sonuçlar: `results/layer1_taban.csv` (kat başına satırlar, `fold = -1` ortalama).\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Katman 1 taban modelleri (RS2 referansı).")
    parser.add_argument("--table", type=Path, default=OUT / "msk_crc.csv")
    parser.add_argument("--folds", type=int, default=FOLDS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--organs", nargs="*", default=None, help="Varsayılan: tüm met_ sütunları")
    parser.add_argument("--synthetic", type=int, metavar="N", help="N satırlık YAPAY tablo üret")
    args = parser.parse_args(argv)

    table = args.table
    if args.synthetic:
        table = OUT / "msk_crc_yapay.csv"
        write_synthetic(table, args.synthetic, args.seed)
        print(f"YAPAY tablo yazıldı: {table} ({args.synthetic} satır)")
    if not table.exists():
        raise SystemExit(
            f"{table} yok. İdil'in tablosunu results/ altına koy "
            "(tools/sprint2/msk.py üretir) veya --synthetic ile hattı dene."
        )

    results, info = run(table, folds=args.folds, seed=args.seed, organs=args.organs)
    print("Sızıntı denetimi — hariç tutulan sütunlar:")
    for item in info["features_dropped"]:
        print(f"  - {item}")
    print(f"Kullanılan girdiler ({len(info['features_used'])}): {', '.join(info['features_used'])}")

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "layer1_taban.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=FIELDS,
        )
        writer.writeheader()
        for row in results:
            writer.writerow(
                {**row, "auroc": round(row["auroc"], 5), "brier": round(row["brier"], 6)}
            )
    REPORT.write_text(summary_lines(results, info, bool(args.synthetic)), encoding="utf-8")
    print(f"\nresults/layer1_taban.csv ve {REPORT.relative_to(ROOT)} yazıldı.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""5 demo vakayı ölçütlere göre seçer ve gerekçesini yazar (Sprint 2, Kübra).

Araştırma prototipi — klinik karar aracı değildir.

Ölçütler (kişisel plan Sprint 2, madde 8):
  1. **Yalnızca CRLM** — CC BY 4.0 olduğu için web'de gösterilebilir.
     (3D-IRCADb CC BY-NC-ND'dir: türevi yayınlanamaz, yalnızca iç test.)
  2. Portal ven maskesi bütün: tek bağlı bileşen (`qc_report.csv` → `portal_vein_components`).
  3. İdil'in kalite raporunda uyarı yok (`flags` boş; kalın dilim / HU şüphesi / kopuk maske yok).
  4. Dilim kalınlığı makul (varsayılan ≤ 5 mm).
  5. Tümörü olan ve olmayan karışık (varsayılan: en az 2 tümörlü, en az 1 tümörsüz).
  6. Çizge çıkarımı başarılı ve şemadan geçmiş (`graph_ozet.csv`).

Girdi : results/qc_report.csv (İdil), results/graph_ozet.csv (tools/run_graph.py)
Çıktı : results/demo_vakalar.csv ve docs/demo_vakalar.md

Kullanım:
    python tools/pick_demo_cases.py
    python tools/pick_demo_cases.py --n 5 --max-slice-mm 5
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
REPORT = ROOT / "docs" / "demo_vakalar.md"


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def to_float(value: str | None) -> float | None:
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None


def to_int(value: str | None) -> int | None:
    number = to_float(value)
    return None if number is None else int(number)


def score_cases(qc: list[dict], graphs: dict[str, dict], args) -> list[dict]:
    """Her vakaya ölçütleri uygular; uygunluk ve gerekçe ile birlikte döner."""
    rows = []
    for record in qc:
        case_id = record.get("case_id", "")
        reasons: list[str] = []
        graph = graphs.get(case_id, {})
        thickness = to_float(record.get("slice_thickness_mm"))
        components = to_int(record.get("portal_vein_components"))
        flags = (record.get("flags") or "").strip()
        tumour_voxels = to_int(record.get("tumor_components"))
        missing = (record.get("missing_masks") or "").strip()

        if not case_id.startswith("CRLM-"):
            reasons.append("CRLM değil (lisans: web'de gösterilemez)")
        if components is None:
            reasons.append("portal bileşen sayısı yok")
        elif components != 1:
            reasons.append(f"portal maske {components} parça")
        if flags:
            reasons.append(f"QC uyarısı: {flags}")
        if thickness is None:
            reasons.append("dilim kalınlığı yok")
        elif thickness > args.max_slice_mm:
            reasons.append(f"dilim {thickness} mm > {args.max_slice_mm} mm")
        if "portal_vein" in missing:
            reasons.append("portal ven maskesi eksik")
        if graph and not to_int(graph.get("schema_ok")):
            reasons.append("çizge şemadan geçmedi")
        if graph.get("error"):
            reasons.append(f"çizge hatası: {graph['error']}")

        rows.append(
            {
                "case_id": case_id,
                "uygun": int(not reasons),
                "tumor": int(bool(tumour_voxels)),
                "portal_vein_components": components if components is not None else "",
                "slice_thickness_mm": thickness if thickness is not None else "",
                "liver_volume_ml": record.get("liver_volume_ml", ""),
                "portal_vein_volume_ml": record.get("portal_vein_volume_ml", ""),
                "graph_nodes": graph.get("nodes", ""),
                "graph_edges": graph.get("edges", ""),
                "root_choice": graph.get("root_choice", ""),
                "gerekce": "; ".join(reasons) or "tüm ölçütler sağlandı",
            }
        )
    return rows


def choose(rows: list[dict], args) -> list[str]:
    """Uygun vakalardan tümörlü/tümörsüz karışımı gözeterek `n` vaka seçer."""
    eligible = [r for r in rows if r["uygun"]]
    eligible.sort(key=lambda r: (-(to_float(r["portal_vein_volume_ml"]) or 0.0), r["case_id"]))
    with_tumour = [r for r in eligible if r["tumor"]]
    without = [r for r in eligible if not r["tumor"]]
    picked = with_tumour[: max(args.min_tumour, 0)] + without[: max(args.min_clean, 0)]
    for record in eligible:
        if len(picked) >= args.n:
            break
        if record not in picked:
            picked.append(record)
    return [r["case_id"] for r in picked[: args.n]]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="5 demo vakayı seç ve gerekçesini yaz.")
    parser.add_argument("--n", type=int, default=5)
    parser.add_argument("--max-slice-mm", type=float, default=5.0)
    parser.add_argument("--min-tumour", type=int, default=2, help="en az kaç tümörlü vaka")
    parser.add_argument("--min-clean", type=int, default=1, help="en az kaç tümörsüz vaka")
    parser.add_argument("--qc", type=Path, default=OUT / "qc_report.csv")
    parser.add_argument("--graphs", type=Path, default=OUT / "graph_ozet.csv")
    args = parser.parse_args(argv)

    qc = read_csv(args.qc)
    if not qc:
        raise SystemExit(
            f"{args.qc} yok veya boş. İdil'in Sprint 2 kalite raporunu results/ altına koy."
        )
    graphs = {r["case_id"]: r for r in read_csv(args.graphs)}
    rows = score_cases(qc, graphs, args)
    selected = choose(rows, args)
    for record in rows:
        record["secildi"] = int(record["case_id"] in selected)

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "demo_vakalar.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: (-r["secildi"], r["case_id"])))

    chosen_rows = [r for r in rows if r["secildi"]]
    table = "\n".join(
        f"| {r['case_id']} | {'var' if r['tumor'] else 'yok'} | {r['slice_thickness_mm']} | "
        f"{r['portal_vein_components']} | {r['graph_nodes']} | {r['root_choice']} |"
        for r in chosen_rows
    )
    REPORT.write_text(
        "# Demo vakalar (Sprint 2, Kübra)\n\n"
        "Araştırma prototipi — klinik karar aracı değildir.\n\n"
        f"Gösterim için {len(chosen_rows)} vaka seçildi. Hepsi **TCIA CRLM** (CC BY 4.0) "
        "koleksiyonundandır; 3D-IRCADb (CC BY-NC-ND 4.0) türevleri yayınlanamadığı için "
        "yalnızca iç testte kullanılır.\n\n"
        "## Seçilen vakalar\n\n"
        "| Vaka | Tümör | Dilim (mm) | Portal bileşen | Çizge düğümü | Kök seçimi |\n"
        "|---|---|---:|---:|---:|---|\n" + table + "\n\n"
        "## Ölçütler\n\n"
        "1. Yalnızca CRLM (lisans).\n"
        "2. Portal ven maskesi tek parça.\n"
        "3. İdil'in kalite raporunda uyarı yok.\n"
        f"4. Dilim kalınlığı ≤ {args.max_slice_mm} mm.\n"
        f"5. Tümörlü ve tümörsüz karışık (en az {args.min_tumour} tümörlü, "
        f"{args.min_clean} tümörsüz).\n"
        "6. Çizge çıkarımı şemadan geçti.\n\n"
        "Vaka başına gerekçe ve elenenler: `results/demo_vakalar.csv`.\n"
        "Kök konumunun görsel kontrolü 3B görüntüleyicide yapılır (Yusuf'un demosu).\n",
        encoding="utf-8",
    )
    print(f"Seçilen: {', '.join(selected) if selected else 'yok'}")
    print(f"{sum(r['uygun'] for r in rows)}/{len(rows)} vaka ölçütleri sağlıyor → demo_vakalar.csv")
    if len(selected) < args.n:
        print(
            f"UYARI: {args.n} vaka istendi, {len(selected)} bulundu "
            "(ölçütleri gevşetmek gerekir)"
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Vaka maskelerinden graph.json ve vessel.glb üretir (Sprint 2, Kübra).

Araştırma prototipi — klinik karar aracı değildir.

Girdi düzeni (İdil'in Sprint 2 teslimi):
    data/nifti/<veri_seti>/<CASE>/ct.nii.gz
    data/masks/<veri_seti>/<CASE>/{portal_vein,liver,hepatic_vein,tumor}.nii.gz
    data/masks/ts/<CASE>/portal_vein_and_splenic_vein.nii.gz   (varsa; kök seçimi için)

Çıktı:
    results/graph_<case>.json          (şemadan geçer: tools/validate.py)
    results/graph_notlar_<case>.json   (kök seçimi, atılan kenar, budama — şemaya girmez)
    results/vessel_<case>.glb          (damar + karaciğer yüzeyi)
    results/graph_ozet.csv             (vaka başına tek satır özet)

Kullanım:
    python tools/run_graph.py --case CRLM-001
    python tools/run_graph.py --all --glb
    python tools/run_graph.py --case IRCAD-01 --prune-mm 2 --no-glb
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.graph.extract import ISO_MM, PRUNE_MM, extract_graph  # noqa: E402
from tools.validate import validate_document  # noqa: E402

DATA = ROOT / "data"
OUT = ROOT / "results"
MASK_NAMES = ("portal_vein", "liver", "hepatic_vein", "tumor")


def dataset_of(case_id: str) -> str:
    return case_id.split("-")[0]


def mask_dir(case_id: str) -> Path:
    return DATA / "masks" / dataset_of(case_id).lower() / case_id


def load_mask(path: Path):
    """NIfTI maskesini RAS+ yönünde okur. (dizi, aralık, affine) döner."""
    import nibabel as nib

    image = nib.as_closest_canonical(nib.load(path))
    array = np.asarray(image.dataobj)
    unique = np.unique(array)
    if not np.isin(unique, [0, 1]).all():
        raise ValueError(f"{path.name}: ikili maske değil (değerler {unique[:6]})")
    spacing = tuple(float(v) for v in image.header.get_zooms()[:3])
    return array.astype(bool), spacing, image.affine


def optional_mask(path: Path, shape: tuple[int, ...]):
    """Varsa maskeyi okur; şekli uyuşmuyorsa yok sayar ve nedenini döner."""
    if not path.exists():
        return None, f"{path.name} yok"
    try:
        array, _, _ = load_mask(path)
    except ValueError as exc:
        return None, str(exc)
    if array.shape != shape:
        return None, f"{path.name}: şekil uyuşmuyor {array.shape} != {shape}"
    return array, ""


def cases_on_disk() -> list[str]:
    found: list[str] = []
    for folder in sorted((DATA / "masks").glob("*/*")):
        if folder.is_dir() and (folder / "portal_vein.nii.gz").exists():
            found.append(folder.name)
    return found


def process(case_id: str, args) -> dict[str, object]:
    """Tek vaka: maske → graph.json (+ .glb). Özet satırı döner."""
    folder = mask_dir(case_id)
    portal_path = folder / "portal_vein.nii.gz"
    if not portal_path.exists():
        raise FileNotFoundError(f"{case_id}: {portal_path} yok")
    portal, spacing, affine = load_mask(portal_path)
    liver, liver_note = optional_mask(folder / "liver.nii.gz", portal.shape)
    ts_path = DATA / "masks" / "ts" / case_id / "portal_vein_and_splenic_vein.nii.gz"
    ts_portal, ts_note = optional_mask(ts_path, portal.shape)

    graph, notes = extract_graph(
        portal,
        spacing,
        affine,
        case_id=case_id,
        dataset=dataset_of(case_id),
        mask_version=args.mask_version,
        liver=liver,
        ts_portal=ts_portal,
        prune_mm=args.prune_mm,
        prune_passes=args.prune_passes,
        iso_mm=None if args.iso_mm <= 0 else args.iso_mm,
    )
    notes["liver_mask"] = liver_note or "var"
    notes["ts_portal_mask"] = ts_note or "var"
    errors = validate_document("graph", graph)
    notes["schema_errors"] = errors

    OUT.mkdir(parents=True, exist_ok=True)
    stem = case_id.lower().replace("-", "_")
    graph_path = OUT / f"graph_{stem}.json"
    graph_path.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / f"graph_notlar_{stem}.json").write_text(
        json.dumps(notes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    glb_info: dict[str, object] = {}
    if args.glb:
        from src.graph.mesh import write_glb

        glb_info = write_glb(
            OUT / f"vessel_{stem}.glb",
            graph,
            liver=liver,
            affine=affine,
            spacing=spacing,
            step=args.mesh_step,
            face_budget=args.face_budget,
        )

    return {
        "case_id": case_id,
        "nodes": len(graph["nodes"]),
        "edges": len(graph["edges"]),
        "leaves": sum(n["type"] == "leaf" for n in graph["nodes"]),
        "root_choice": notes["root_choice"],
        "components_before": notes["components_before"],
        "dropped_edges_cycles": notes["dropped_edges_cycles"],
        "pruned_leaves": notes["pruned_leaves"],
        "radius_min_mm": round(min(e["radius_mm"] for e in graph["edges"]), 3),
        "radius_max_mm": round(max(e["radius_mm"] for e in graph["edges"]), 3),
        "total_length_mm": round(sum(e["length_mm"] for e in graph["edges"]), 1),
        "liver_mask": notes["liver_mask"],
        "ts_portal_mask": notes["ts_portal_mask"],
        "glb_mb": glb_info.get("mb", ""),
        "schema_ok": int(not errors),
        "error": "",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Maskeden damar çizgesi ve 3B model üretir.")
    parser.add_argument("--case", action="append", default=[], help="Vaka kimliği (CRLM-001)")
    parser.add_argument("--all", action="store_true", help="data/masks altındaki tüm vakalar")
    parser.add_argument("--prune-mm", type=float, default=PRUNE_MM)
    parser.add_argument("--prune-passes", type=int, default=1)
    parser.add_argument("--iso-mm", type=float, default=ISO_MM, help="0 = yeniden örnekleme yok")
    parser.add_argument("--mask-version", default="gt", help="gt = elle etiket, pred-v1 = nnU-Net")
    parser.add_argument("--mesh-step", type=int, default=2)
    parser.add_argument("--face-budget", type=int, default=40_000)
    glb = parser.add_mutually_exclusive_group()
    glb.add_argument("--glb", dest="glb", action="store_true", default=True)
    glb.add_argument("--no-glb", dest="glb", action="store_false")
    args = parser.parse_args(argv)

    cases = args.case or (cases_on_disk() if args.all else [])
    if not cases:
        parser.error("En az bir --case ver veya --all kullan (data/masks altında vaka bulunamadı)")

    rows: list[dict[str, object]] = []
    failures = 0
    for i, case_id in enumerate(cases, 1):
        print(f"[{i}/{len(cases)}] {case_id}", flush=True)
        try:
            row = process(case_id, args)
            if not row["schema_ok"]:
                failures += 1
                print(f"  UYARI {case_id}: şema hatası var (notlar dosyasına bak)")
            else:
                print(
                    f"  düğüm {row['nodes']}, kenar {row['edges']}, "
                    f"kök: {row['root_choice']}, budanan {row['pruned_leaves']}"
                )
        except Exception as exc:  # vaka atlanır, diğerleriyle devam edilir
            failures += 1
            row = {"case_id": case_id, "error": str(exc), "schema_ok": 0}
            print(f"  HATA {case_id}: {exc}")
        rows.append(row)

    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (OUT / "graph_ozet.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\n{len(rows) - failures}/{len(rows)} vaka tamam → results/graph_ozet.csv")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

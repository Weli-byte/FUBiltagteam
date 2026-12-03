"""Teslim dosyalarını JSON şemalarına ve anlamsal kurallara karşı doğrular.

Kullanım:
    python tools/validate.py                       # docs/examples altındaki tüm örnekleri sınar
    python tools/validate.py dosya.json --schema graph   # tek bir dosyayı doğrular
    python tools/validate.py results/graph_crlm_001.json # şema adı dosya adından çıkarılır

Örnek klasörü düzeni: docs/examples/<şema_adı>/gecerli_*.json ve gecersiz_*.json.
Geçerli örnekler hatasız geçmeli; geçersiz örnekler en az bir hatayla REDDEDİLMELİ.
Çıkış kodu: 0 = her şey yolunda, 1 = sorun var.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "docs" / "schemas"
EXAMPLES_DIR = ROOT / "docs" / "examples"

SCHEMA_NAMES = (
    "graph",
    "simulation",
    "ctc_paths",
    "segments",
    "profile",
    "organ_risk",
    "model_coefficients",
)

PROB_TOL = 1e-3  # olasılık toplamları için tolerans
SMALL_GROUP_N = 30  # bu sayının altındaki gruplar "yeterli veri yok"
MSI_H_THRESHOLD = 10.0  # MSIsensor skoru >= 10 → MSI-H


# --------------------------------------------------------------------------- şemalar


def load_schema(name: str) -> dict[str, Any]:
    path = SCHEMA_DIR / f"{name}.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


_VALIDATORS: dict[str, Draft202012Validator] = {}


def get_validator(name: str) -> Draft202012Validator:
    if name not in _VALIDATORS:
        _VALIDATORS[name] = Draft202012Validator(load_schema(name))
    return _VALIDATORS[name]


def _where(error: ValidationError) -> str:
    parts = [str(p) for p in error.absolute_path]
    return "/".join(parts) if parts else "(kök)"


def _turkish(error: ValidationError) -> str:
    v, val = error.validator, error.validator_value
    inst = error.instance
    if v == "required":
        missing = error.message.split("'")[1] if "'" in error.message else error.message
        return f"zorunlu alan eksik: '{missing}'"
    if v == "type":
        return f"tür yanlış: {inst!r} değeri {val} olmalı"
    if v == "minimum":
        return f"{inst!r} değeri en az {val} olmalı"
    if v == "maximum":
        return f"{inst!r} değeri en fazla {val} olmalı"
    if v == "exclusiveMinimum":
        return f"{inst!r} değeri {val} değerinden büyük olmalı (birim pozitif olmalı)"
    if v == "pattern":
        return f"{inst!r} biçimi uymuyor (beklenen desen: {val})"
    if v == "enum":
        return f"{inst!r} izin verilen değerlerden değil: {val}"
    if v == "const":
        return f"{inst!r} yerine {val!r} olmalı"
    if v == "additionalProperties":
        return f"şemada olmayan alan: {error.message}"
    if v in ("minItems", "maxItems"):
        return f"eleman sayısı uygun değil ({v} = {val})"
    if v == "uniqueItems":
        return "dizide tekrar eden eleman var"
    if v == "oneOf":
        return f"{inst!r} izin verilen biçimlerin hiçbirine uymuyor"
    if v == "minProperties":
        return f"en az {val} alan olmalı"
    return error.message


def schema_errors(name: str, doc: Any) -> list[str]:
    validator = get_validator(name)
    errors = sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
    return [f"{_where(e)}: {_turkish(e)}" for e in errors]


# --------------------------------------------------------------------------- anlamsal kurallar


def _close(a: float, b: float, tol: float = PROB_TOL) -> bool:
    return math.isclose(a, b, abs_tol=tol)


def _interval_errors(items: list[dict], key: str, label: str) -> list[str]:
    out = []
    for i, it in enumerate(items):
        if not it["p_lo"] <= it["p_mean"] <= it["p_hi"]:
            out.append(f"{label}/{i} ({it[key]}): p_lo <= p_mean <= p_hi olmalı")
    return out


def check_graph(doc: dict) -> list[str]:
    out: list[str] = []
    nodes = doc["nodes"]
    ids = [n["id"] for n in nodes]
    if len(ids) != len(set(ids)):
        out.append("nodes: tekrar eden düğüm id'si var")
    by_id = {n["id"]: n for n in nodes}
    root = doc["root_id"]
    if root not in by_id:
        return out + [f"root_id {root} düğümler arasında yok"]
    roots = [n["id"] for n in nodes if n["type"] == "root"]
    if roots != [root]:
        out.append(f"tam olarak bir kök olmalı ve root_id ile aynı olmalı (bulunan: {roots})")

    children: dict[int, list[int]] = {i: [] for i in by_id}
    parents: dict[int, int] = {}
    for j, e in enumerate(doc["edges"]):
        a, b = e["from"], e["to"]
        if a not in by_id or b not in by_id:
            out.append(f"edges/{j}: olmayan düğüme bağlanıyor ({a} -> {b})")
            continue
        if b in parents:
            out.append(f"edges/{j}: düğüm {b} birden çok ebeveyne sahip (ağaç olmalı)")
        parents[b] = a
        children[a].append(b)
    if root in parents:
        out.append("kök düğüme gelen kenar olmamalı (yönler kökten dışarı)")
    if out:
        return out

    # kökten erişilebilirlik ve döngüsüzlük
    seen: set[int] = set()
    stack = [root]
    while stack:
        cur = stack.pop()
        if cur in seen:
            return ["çizgede döngü var"]
        seen.add(cur)
        stack.extend(children[cur])
    unreachable = set(by_id) - seen
    if unreachable:
        sample = sorted(unreachable)[:10]
        out.append(f"kökten erişilemeyen düğümler (çizge tek parça değil): {sample}")

    for nid, n in by_id.items():
        is_leaf = not children[nid]
        if nid != root and is_leaf and n["type"] != "leaf":
            out.append(f"düğüm {nid}: çocuğu yok, type 'leaf' olmalı")
        if not is_leaf and n["type"] == "leaf":
            out.append(f"düğüm {nid}: çocuğu var, type 'leaf' olamaz")
        if n["type"] != "leaf" and n["segment_id"] is not None:
            out.append(f"düğüm {nid}: segment_id yalnızca yapraklarda dolu olur")
    return out


def check_simulation(doc: dict) -> list[str]:
    out: list[str] = []
    segs = doc["segments"]
    ids = [s["id"] for s in segs]
    if len(ids) != len(set(ids)):
        out.append("segments: tekrar eden segment id'si var")
    out += _interval_errors(segs, "id", "segments")

    total = sum(s["p_mean"] for s in segs) + doc["unassigned_fraction"]
    if not _close(total, 1.0):
        out.append(
            f"segment olasılıkları + unassigned_fraction toplamı 1 olmalı (bulunan {total:.4f})"
        )

    p = {s["id"]: s["p_mean"] for s in segs}
    lobes = doc["lobes"]
    expected = {
        "right": sum(p.get(i, 0.0) for i in (5, 6, 7, 8)),
        "left": sum(p.get(i, 0.0) for i in (2, 3, 4)),
        "caudate": p.get(1, 0.0),
    }
    for lobe, val in expected.items():
        if not _close(lobes[lobe], val):
            out.append(f"lobes.{lobe} = {lobes[lobe]} segment toplamıyla uyuşmuyor ({val:.4f})")

    noise = doc["params"]["radius_noise"]
    if noise is not None and not noise[0] <= 1.0 <= noise[1]:
        out.append("params.radius_noise: [alt, üst] ve alt <= 1 <= üst olmalı")

    gp = doc["graph_perturbation"]
    if gp is not None:
        if len(gp["p_lo"]) != len(segs) or len(gp["p_hi"]) != len(segs):
            out.append("graph_perturbation: p_lo/p_hi uzunluğu segments ile aynı olmalı")
        elif any(lo > hi for lo, hi in zip(gp["p_lo"], gp["p_hi"], strict=True)):
            out.append("graph_perturbation: her segmentte p_lo <= p_hi olmalı")
    return out


def check_ctc_paths(doc: dict) -> list[str]:
    if doc["n_paths"] != len(doc["paths"]):
        return [f"n_paths ({doc['n_paths']}) paths uzunluğuyla ({len(doc['paths'])}) aynı değil"]
    return []


def check_segments(doc: dict) -> list[str]:
    ids = [s["id"] for s in doc["segments"]]
    return ["segments: tekrar eden id var"] if len(ids) != len(set(ids)) else []


def check_profile(doc: dict) -> list[str]:
    score, status = doc["msi_score"], doc["msi_status"]
    if score is None:
        return []
    if score >= MSI_H_THRESHOLD and status != "MSI-H":
        return [f"msi_score {score} >= {MSI_H_THRESHOLD}; msi_status 'MSI-H' olmalı"]
    if score < MSI_H_THRESHOLD and status == "MSI-H":
        return [f"msi_score {score} < {MSI_H_THRESHOLD}; msi_status 'MSI-H' olamaz"]
    return []


def check_organ_risk(doc: dict) -> list[str]:
    out: list[str] = []
    names = [o["name"] for o in doc["organs"]]
    if len(names) != len(set(names)):
        out.append("organs: tekrar eden organ adı var")
    out += _interval_errors(doc["organs"], "name", "organs")
    total = sum(s["p"] for s in doc["sampled_sets"])
    if total > 1.0 + PROB_TOL:
        out.append(f"sampled_sets olasılıkları toplamı 1'i aşıyor ({total:.4f})")
    should_warn = doc["similar_patient_count"] < SMALL_GROUP_N
    if doc["small_group_warning"] != should_warn:
        out.append(
            f"small_group_warning {should_warn} olmalı "
            f"(similar_patient_count = {doc['similar_patient_count']}, eşik {SMALL_GROUP_N})"
        )
    return out


def check_model_coefficients(doc: dict) -> list[str]:
    out: list[str] = []
    n_feat = len(doc["features"])
    if len(doc["scaler"]["mean"]) != n_feat or len(doc["scaler"]["scale"]) != n_feat:
        out.append("scaler.mean ve scaler.scale uzunluğu features ile aynı olmalı")
    chain, organs = doc["chain_order"], doc["organs"]
    if set(chain) != set(organs):
        out.append("chain_order ile organs anahtarları aynı küme olmalı")
        return out
    for i, name in enumerate(chain):
        m = organs[name]
        want = n_feat + i
        if len(m["coef"]) != want:
            out.append(f"organs.{name}.coef uzunluğu {want} olmalı (özellik + önceki {i} organ)")
        for r, row in enumerate(m["bootstrap"]):
            if len(row) != want + 1:
                out.append(f"organs.{name}.bootstrap/{r}: uzunluk {want + 1} olmalı")
                break
    return out


SEMANTIC_CHECKS: dict[str, Callable[[dict], list[str]]] = {
    "graph": check_graph,
    "simulation": check_simulation,
    "ctc_paths": check_ctc_paths,
    "segments": check_segments,
    "profile": check_profile,
    "organ_risk": check_organ_risk,
    "model_coefficients": check_model_coefficients,
}


# --------------------------------------------------------------------------- dış arayüz


def validate_document(name: str, doc: Any) -> list[str]:
    """Önce şema, şema geçerse anlamsal kurallar. Hata listesi döner (boş = geçerli)."""
    errors = schema_errors(name, doc)
    if errors:
        return errors
    return SEMANTIC_CHECKS[name](doc)


def validate_file(path: Path, name: str) -> list[str]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"JSON okunamadı: {exc}"]
    return validate_document(name, doc)


def infer_schema(path: Path) -> str | None:
    stem = path.name.lower()
    for name in sorted(SCHEMA_NAMES, key=len, reverse=True):
        if stem.startswith(name):
            return name
    return None


def check_examples() -> list[str]:
    """Tüm örnekleri sınar; sorun listesi döner."""
    problems: list[str] = []
    for name in SCHEMA_NAMES:
        folder = EXAMPLES_DIR / name
        valid = sorted(folder.glob("gecerli_*.json"))
        invalid = sorted(folder.glob("gecersiz_*.json"))
        if not valid:
            problems.append(f"{name}: hiç geçerli örnek yok ({folder})")
        if not invalid:
            problems.append(f"{name}: hiç geçersiz örnek yok ({folder})")
        for f in valid:
            for err in validate_file(f, name):
                problems.append(f"{f.relative_to(ROOT)}: {err}")
        for f in invalid:
            if not validate_file(f, name):
                problems.append(
                    f"{f.relative_to(ROOT)}: geçersiz olması gerekirken KABUL EDİLDİ "
                    "(şema veya anlamsal kontrol eksik)"
                )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="JSON teslim dosyalarını doğrular.")
    parser.add_argument("files", nargs="*", type=Path, help="Doğrulanacak dosyalar")
    parser.add_argument("--schema", choices=SCHEMA_NAMES, help="Şema adı (yoksa dosya adından)")
    args = parser.parse_args(argv)

    for name in SCHEMA_NAMES:  # şemaların kendisi bozuksa hemen dur
        load_schema(name)

    if not args.files:
        problems = check_examples()
        for p in problems:
            print(f"HATA  {p}")
        if problems:
            print(f"\n{len(problems)} sorun bulundu.")
            return 1
        print(
            f"Tamam: {len(SCHEMA_NAMES)} şema, tüm geçerli örnekler geçti, "
            "geçersizler reddedildi."
        )
        return 0

    status = 0
    for f in args.files:
        name = args.schema or infer_schema(f)
        if name is None:
            print(f"HATA  {f}: şema adı çıkarılamadı; --schema ile belirt")
            status = 1
            continue
        errors = validate_file(f, name)
        if errors:
            status = 1
            for err in errors:
                print(f"HATA  {f} [{name}]: {err}")
        else:
            print(f"Tamam {f} [{name}]")
    return status


if __name__ == "__main__":
    sys.exit(main())

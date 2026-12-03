"""Şema testleri: her şema için geçerli örnek geçer, geçersiz örnek reddedilir."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from tools import validate

EXAMPLES = validate.EXAMPLES_DIR


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _examples(schema: str, prefix: str) -> list[Path]:
    return sorted((EXAMPLES / schema).glob(f"{prefix}_*.json"))


@pytest.mark.parametrize("schema", validate.SCHEMA_NAMES)
def test_gecerli_ornekler_gecer(schema):
    files = _examples(schema, "gecerli")
    assert files, f"{schema} için geçerli örnek yok"
    for f in files:
        assert validate.validate_file(f, schema) == [], f.name


@pytest.mark.parametrize("schema", validate.SCHEMA_NAMES)
def test_gecersiz_ornekler_reddedilir(schema):
    files = _examples(schema, "gecersiz")
    assert files, f"{schema} için geçersiz örnek yok"
    for f in files:
        assert validate.validate_file(f, schema), f"{f.name} kabul edildi"


@pytest.mark.parametrize("schema", validate.SCHEMA_NAMES)
def test_sema_dosyasi_gecerli_ve_ortak_alanlar_zorunlu(schema):
    s = validate.load_schema(schema)
    Draft202012Validator.check_schema(s)
    assert "schema_version" in s["required"]
    assert "created_at" in s["required"]


def test_ornek_uretici_deterministik(tmp_path, monkeypatch):
    """make_examples tekrar çalışınca depodaki örneklerle birebir aynı çıktı verir."""
    from tools import make_examples

    monkeypatch.setattr(make_examples, "OUT", tmp_path)
    monkeypatch.setattr(make_examples, "ROOT", tmp_path.parent)
    make_examples.main()
    produced = {p.relative_to(tmp_path) for p in tmp_path.rglob("*.json")}
    committed = {p.relative_to(EXAMPLES) for p in EXAMPLES.rglob("*.json")}
    assert produced == committed
    for rel in produced:
        assert (tmp_path / rel).read_bytes() == (EXAMPLES / rel).read_bytes(), str(rel)


# --------------------------------------------------------------------------- anlamsal kurallar


@pytest.fixture
def graph():
    return _load(EXAMPLES / "graph" / "gecerli_toy_001.json")


def test_graph_dongu_yakalanir(graph):
    g = copy.deepcopy(graph)
    # kökü yaprağa bağlayan ters kenar: kök artık ebeveynli
    g["edges"].append({"from": 7, "to": 0, "length_mm": 5.0, "radius_mm": 1.0})
    assert validate.validate_document("graph", g)


def test_graph_kopuk_dugum_yakalanir(graph):
    g = copy.deepcopy(graph)
    g["nodes"].append({"id": 99, "x": 0, "y": 0, "z": 0, "type": "leaf", "segment_id": None})
    errors = validate.validate_document("graph", g)
    assert any("erişilemeyen" in e for e in errors)


def test_simulation_lob_toplami_tutarli_olmali():
    s = _load(EXAMPLES / "simulation" / "gecerli_toy_001_k2.json")
    s["lobes"]["right"] = 0.9
    assert any("lobes.right" in e for e in validate.validate_document("simulation", s))


def test_organ_risk_kucuk_grup_esigi():
    r = _load(EXAMPLES / "organ_risk" / "gecerli_p_003.json")
    assert r["similar_patient_count"] < 30 and r["small_group_warning"] is True
    assert validate.validate_document("organ_risk", r) == []


def test_hata_mesajlari_turkce():
    p = _load(EXAMPLES / "profile" / "gecersiz_created_at_yok.json")
    errors = validate.validate_document("profile", p)
    assert any("zorunlu alan eksik" in e for e in errors)


def test_komut_satiri_basarili():
    root = Path(validate.__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "tools/validate.py"], cwd=root, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stdout + result.stderr

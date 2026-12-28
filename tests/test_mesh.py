"""vessel.glb üretimi testleri: dosya okunabilir, koordinatlar dünya (RAS+, mm) sisteminde."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.graph.mesh import surface_mesh, vessel_mesh, write_glb  # noqa: E402

GRAPH = {
    "schema_version": "1.0",
    "created_at": "2026-12-28T00:00:00Z",
    "case_id": "TOY-001",
    "source": {"dataset": "TOY", "mask_version": "yapay"},
    "voxel_spacing_mm": [0.8, 0.8, 1.5],
    "root_id": 0,
    "nodes": [
        {"id": 0, "x": 0.0, "y": 0.0, "z": 0.0, "type": "root", "segment_id": None},
        {"id": 1, "x": 0.0, "y": 0.0, "z": 40.0, "type": "branch", "segment_id": None},
        {"id": 2, "x": -20.0, "y": 5.0, "z": 70.0, "type": "leaf", "segment_id": None},
        {"id": 3, "x": 25.0, "y": -5.0, "z": 70.0, "type": "leaf", "segment_id": None},
    ],
    "edges": [
        {"from": 0, "to": 1, "length_mm": 40.0, "radius_mm": 4.0},
        {"from": 1, "to": 2, "length_mm": 36.4, "radius_mm": 3.0},
        {"from": 1, "to": 3, "length_mm": 39.4, "radius_mm": 2.0},
    ],
}


def test_damar_mesh_kenar_basina_silindir():
    mesh = vessel_mesh(GRAPH, sides=8)
    assert len(mesh.faces) > 0
    # Üç kenar × 8 kenarlı silindir: köşe sayısı kenar sayısıyla ölçeklenir.
    assert len(mesh.vertices) >= 3 * 8
    lower, upper = mesh.bounds
    assert lower[2] <= 0.0 + 1e-6 and upper[2] >= 70.0 - 1e-6, "z aralığı düğümleri kapsamalı"
    assert lower[0] <= -20.0 and upper[0] >= 25.0, "x aralığı dalları kapsamalı"


def test_glb_yazilir_ve_geri_okunur(tmp_path):
    import trimesh

    mask = np.zeros((40, 40, 40), dtype=np.uint8)
    mask[8:32, 8:32, 8:32] = 1
    affine = np.diag([1.0, 1.0, 1.0, 1.0])
    info = write_glb(
        tmp_path / "vessel_toy_001.glb",
        GRAPH,
        liver=mask,
        affine=affine,
        spacing=(1.0, 1.0, 1.0),
        step=2,
        face_budget=5_000,
    )
    assert info["bytes"] > 0
    assert info["mb"] < 5.0, "vaka başına hedef 5 MB altı"
    assert info["vessel_faces"] > 0 and info["liver_faces"] > 0
    scene = trimesh.load(tmp_path / "vessel_toy_001.glb")
    assert isinstance(scene, trimesh.Scene)
    assert len(scene.geometry) == 2, "damar + karaciğer"


def test_karaciger_yuzeyi_dunya_koordinatinda():
    """Yüzey, affine ile dünya koordinatına (mm) taşınır."""
    mask = np.zeros((30, 30, 30), dtype=np.uint8)
    mask[10:20, 10:20, 10:20] = 1
    affine = np.diag([2.0, 2.0, 2.0, 1.0])
    affine[:3, 3] = [-100.0, -50.0, -10.0]
    mesh = surface_mesh(mask, affine, (2.0, 2.0, 2.0), step=1, face_budget=0)
    lower, upper = mesh.bounds
    # Voksel 10 → dünya -100 + 20 = -80; voksel 19 → -100 + 38 = -62 (±1 voksel sınır payı)
    assert -84.0 <= lower[0] <= -78.0, lower
    assert -64.0 <= upper[0] <= -58.0, upper


def test_kenarsiz_cizge_hata_verir():
    import pytest

    empty = {**GRAPH, "edges": []}
    with pytest.raises(ValueError):
        vessel_mesh(empty)

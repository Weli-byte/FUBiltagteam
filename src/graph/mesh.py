"""graph.json + karaciğer maskesinden `vessel.glb` üretir (Sprint 2, Kübra).

Araştırma prototipi — klinik karar aracı değildir.

İki mesh:
  * `damar`: her kenar, kenarın yarıçapında bir silindir
  * `karaciger`: maskeden marching cubes, ardından sadeleştirme

Koordinatlar NIfTI dünya koordinatıdır (RAS+, mm). Three.js eksen dönüşümünü Yusuf yapar
(`docs/kurallar.md` §3). Dosya boyutu hedefi: vaka başına 5 MB altı.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

CYLINDER_SIDES = 8  # silindir kesitindeki köşe sayısı (az = küçük dosya)
LIVER_FACE_BUDGET = 40_000  # sadeleştirme hedefi
MIN_RADIUS_MM = 0.2  # görüntülenebilir en küçük yarıçap


def vessel_mesh(graph: dict[str, Any], sides: int = CYLINDER_SIDES):
    """Çizgenin kenarlarını silindir olarak birleştirip tek bir mesh döner."""
    import trimesh

    nodes = {n["id"]: np.array([n["x"], n["y"], n["z"]], dtype=float) for n in graph["nodes"]}
    parts = []
    for edge in graph["edges"]:
        a, b = nodes[edge["from"]], nodes[edge["to"]]
        if np.linalg.norm(b - a) <= 0:
            continue
        parts.append(
            trimesh.creation.cylinder(
                radius=max(float(edge["radius_mm"]), MIN_RADIUS_MM),
                segment=np.array([a, b]),
                sections=sides,
            )
        )
    if not parts:
        raise ValueError("Çizgede silindire çevrilecek kenar yok")
    mesh = trimesh.util.concatenate(parts)
    mesh.visual.face_colors = [200, 60, 60, 255]
    return mesh


def surface_mesh(
    mask: np.ndarray,
    affine: np.ndarray,
    spacing: tuple[float, float, float],
    *,
    step: int = 2,
    face_budget: int = LIVER_FACE_BUDGET,
):
    """İkili maskeden yüzey mesh'i: marching cubes + sadeleştirme. Dünya koordinatında (mm)."""
    import trimesh
    from nibabel.affines import apply_affine
    from skimage.measure import marching_cubes

    volume = np.asarray(mask).astype(np.uint8)
    if not volume.any():
        raise ValueError("Yüzey için maske boş")
    verts, faces, _, _ = marching_cubes(volume, level=0.5, step_size=step)
    verts = apply_affine(np.asarray(affine, dtype=float), verts)
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    if face_budget and len(mesh.faces) > face_budget:
        try:
            mesh = mesh.simplify_quadric_decimation(face_count=face_budget)
        except Exception:  # sadeleştirme eklentisi yoksa ham mesh kalır
            pass
    mesh.visual.face_colors = [180, 170, 160, 110]
    return mesh


def write_glb(
    path: Path,
    graph: dict[str, Any],
    *,
    liver: np.ndarray | None = None,
    affine: np.ndarray | None = None,
    spacing: tuple[float, float, float] | None = None,
    step: int = 2,
    face_budget: int = LIVER_FACE_BUDGET,
) -> dict[str, Any]:
    """`vessel.glb` yazar ve mesh sayılarını döner."""
    import trimesh

    scene = trimesh.Scene()
    vessel = vessel_mesh(graph)
    scene.add_geometry(vessel, geom_name="damar")
    info = {"vessel_faces": int(len(vessel.faces)), "liver_faces": 0}
    if liver is not None:
        if affine is None or spacing is None:
            raise ValueError("Karaciğer yüzeyi için affine ve voksel aralığı gerekir")
        surface = surface_mesh(liver, affine, spacing, step=step, face_budget=face_budget)
        scene.add_geometry(surface, geom_name="karaciger")
        info["liver_faces"] = int(len(surface.faces))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(scene.export(file_type="glb"))
    info["bytes"] = path.stat().st_size
    info["mb"] = round(info["bytes"] / 1_048_576, 3)
    return info

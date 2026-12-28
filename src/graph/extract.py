"""Portal ven maskesinden damar çizgesi çıkarımı (Sprint 2, Kübra).

Araştırma prototipi — klinik karar aracı değildir.

Girdi: ikili portal ven maskesi (NIfTI, RAS+), isteğe bağlı karaciğer maskesi ve
TotalSegmentator `portal_vein_and_splenic_vein` maskesi.
Çıktı: `docs/schemas/graph.schema.json` ile uyumlu graph.json sözlüğü + notlar.

Adımlar (kişisel plan Sprint 2, madde 5) — her biri ayrı fonksiyon, tek başına test edilebilir:

1. `largest_component` + `close_holes`  — temizleme
2. `skeletonize_mask`                   — 3B iskelet
3. `branch_table`                       — skan ile dal tablosu
4. `radius_field` / dal yarıçapı        — distance_transform_edt (mm)
5. `prune_short_leaves`                 — ucu açık kısa dalları buda
6. `choose_root`                        — portal gövdenin karaciğere en yakın ucu
7. `orient_from_root`                   — kökten BFS/Dijkstra, döngüleri kır
8. `node_types`                         — root / branch / leaf
9. `to_graph_json`                      — şemaya uygun çıktı

Birimler: uzunluk ve yarıçap mm; koordinatlar NIfTI dünya koordinatı (RAS+, mm).
"""

from __future__ import annotations

import heapq
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import numpy as np

SCHEMA_VERSION = "1.0"
PRUNE_MM = 3.0  # plan: ucu açık ve 3 mm'den kısa dallar gürültüdür
CLOSE_RADIUS_VOX = 1  # plan: 1–2 voksel yarıçaplı morfolojik kapama
ISO_MM = 1.0  # iskeletleştirme izotropik ızgarada yapılır (bkz. to_isotropic)


def _follow(extra: np.ndarray, offset: tuple[int, int, int], shape: tuple[int, ...]) -> np.ndarray:
    """Yardımcı maskeyi ana maskeyle aynı kırpmaya taşır."""
    i, j, k = offset
    sub = np.asarray(extra).astype(bool)[i : i + shape[0], j : j + shape[1], k : k + shape[2]]
    return _fit(sub, shape)


def _fit_values(array: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """`_fit`in ondalık diziler için hâli (yarıçap alanı)."""
    out = np.zeros(shape, dtype=float)
    cut = tuple(slice(0, min(a, b)) for a, b in zip(array.shape, shape, strict=True))
    out[cut] = array[cut]
    return out


def _fit(array: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """Yuvarlama farklarına karşı diziyi hedef şekle kırpar veya sıfırla doldurur."""
    out = np.zeros(shape, dtype=bool)
    cut = tuple(slice(0, min(a, b)) for a, b in zip(array.shape, shape, strict=True))
    out[cut] = array[cut]
    return out


# --------------------------------------------------------------------- 1. temizleme


def largest_component(mask: np.ndarray) -> tuple[np.ndarray, int]:
    """En büyük bağlı bileşeni (26 komşuluk) tutar. (maske, bileşen sayısı) döner."""
    from scipy import ndimage

    binary = np.asarray(mask).astype(bool)
    if not binary.any():
        raise ValueError("Maske boş: işaretli voksel yok")
    labels, count = ndimage.label(binary, structure=np.ones((3, 3, 3), dtype=np.uint8))
    if count <= 1:
        return binary, int(count)
    sizes = np.bincount(labels.ravel())
    sizes[0] = 0
    return labels == int(sizes.argmax()), int(count)


def close_holes(mask: np.ndarray, radius_vox: int = CLOSE_RADIUS_VOX) -> np.ndarray:
    """Küçük delikleri morfolojik kapama ile kapatır (yarıçap voksel cinsinden)."""
    from scipy import ndimage

    if radius_vox <= 0:
        return np.asarray(mask).astype(bool)
    r = int(radius_vox)
    size = 2 * r + 1
    grid = np.indices((size, size, size)) - r
    ball = (grid**2).sum(axis=0) <= r**2
    return ndimage.binary_closing(np.asarray(mask).astype(bool), structure=ball)


def clean_mask(
    mask: np.ndarray, radius_vox: int = CLOSE_RADIUS_VOX
) -> tuple[np.ndarray, dict[str, int]]:
    """Temizleme adımı: kapama + en büyük bileşen. İkinci değer not sözlüğüdür."""
    closed = close_holes(mask, radius_vox)
    kept, components = largest_component(closed)
    notes = {
        "input_voxels": int(np.count_nonzero(mask)),
        "components_before": components,
        "kept_voxels": int(np.count_nonzero(kept)),
    }
    return kept, notes


# --------------------------------------------------------- 1b. kırpma ve izotropik ızgara


def crop_to_mask(
    mask: np.ndarray, affine: np.ndarray, margin_vox: int = 4
) -> tuple[np.ndarray, np.ndarray, tuple[int, int, int]]:
    """Maskeyi sınırlayıcı kutusuna (+ kenar payı) kırpar ve affine'i buna göre kaydırır.

    BT hacminin tamamında iskelet ve uzaklık dönüşümü gereksiz yere büyük bellek ister;
    damar hacmin küçük bir bölümünü kaplar. (kırpılmış maske, yeni affine, offset) döner.
    """
    binary = np.asarray(mask).astype(bool)
    if not binary.any():
        raise ValueError("Maske boş: kırpılacak voksel yok")
    idx = np.array(np.nonzero(binary))
    lo = np.maximum(idx.min(axis=1) - margin_vox, 0)
    hi = np.minimum(idx.max(axis=1) + margin_vox + 1, binary.shape)
    sub = binary[lo[0] : hi[0], lo[1] : hi[1], lo[2] : hi[2]]
    moved = np.array(affine, dtype=float, copy=True)
    moved[:3, 3] = affine[:3, :3] @ lo.astype(float) + affine[:3, 3]
    return sub, moved, (int(lo[0]), int(lo[1]), int(lo[2]))


def to_isotropic(
    mask: np.ndarray,
    spacing: tuple[float, float, float],
    affine: np.ndarray,
    target_mm: float,
) -> tuple[np.ndarray, tuple[float, float, float], np.ndarray]:
    """Maskeyi `target_mm` izotropik ızgaraya taşır (en yakın komşu).

    **Neden gerekli:** `skimage.morphology.skeletonize` ve `skan` 3B'de voksellerin eşit
    kenarlı olduğunu varsayar. Anizotropik BT'de (ör. 0,8 × 0,8 × 1,5 mm) kalın bir damar
    gövdesi voksel uzayında "uzun" değil "geniş" görünür; iskelet gövdeyi bir levhaya
    indirger ve ana dal kaybolur (ölçüldü: 40 mm'lik gövde 3,4 mm'ye düştü).
    Yeniden örnekleme bu hatayı ortadan kaldırır; uzunluk ve yarıçap yine mm cinsindendir.
    """
    from scipy import ndimage

    factors = tuple(float(s) / float(target_mm) for s in spacing)
    if all(abs(f - 1.0) < 1e-6 for f in factors):
        return np.asarray(mask).astype(bool), tuple(float(s) for s in spacing), np.asarray(affine)
    resampled = ndimage.zoom(np.asarray(mask).astype(np.uint8), factors, order=0) > 0
    scaled = np.array(affine, dtype=float, copy=True)
    # i_orijinal = i_izotropik * (hedef / aralık); affine'in dönüş bloğu buna göre ölçeklenir.
    scaled[:3, :3] = affine[:3, :3] @ np.diag([float(target_mm) / float(s) for s in spacing])
    iso = (float(target_mm), float(target_mm), float(target_mm))
    return resampled, iso, scaled


# --------------------------------------------------------------------- 2. iskelet


def skeletonize_mask(mask: np.ndarray) -> np.ndarray:
    """3B iskelet (skimage.morphology.skeletonize)."""
    from skimage.morphology import skeletonize

    skeleton = skeletonize(np.asarray(mask).astype(bool))
    if not skeleton.any():
        raise ValueError("İskelet boş: maske inceltmeye uygun değil")
    return skeleton.astype(bool)


# --------------------------------------------------------------------- 4. yarıçap alanı


def radius_field(mask: np.ndarray, spacing: tuple[float, float, float]) -> np.ndarray:
    """Maske içindeki her voksel için en yakın arka plana mm cinsinden uzaklık.

    Bu uzaklık, damar kesitinin yerel yarıçapıdır (plan madde 5.4).
    """
    from scipy import ndimage

    return ndimage.distance_transform_edt(np.asarray(mask).astype(bool), sampling=spacing)


# --------------------------------------------------------------------- 3. dal tablosu


@dataclass
class Branch:
    """İki iskelet düğümü arasındaki damar parçası."""

    src: int
    dst: int
    length_mm: float
    radius_mm: float
    path: np.ndarray  # (m, 3) voksel indeksleri


@dataclass
class SkeletonGraph:
    """Yönsüz iskelet çizgesi: düğüm koordinatları (voksel) + dallar."""

    coords: dict[int, np.ndarray]
    branches: list[Branch]
    notes: dict[str, Any] = field(default_factory=dict)

    def neighbours(self) -> dict[int, list[tuple[int, int]]]:
        """düğüm -> [(komşu, dal indeksi), ...]"""
        out: dict[int, list[tuple[int, int]]] = defaultdict(list)
        for i, b in enumerate(self.branches):
            out[b.src].append((b.dst, i))
            out[b.dst].append((b.src, i))
        return out


def branch_table(
    skeleton: np.ndarray,
    spacing: tuple[float, float, float],
    radius: np.ndarray,
) -> SkeletonGraph:
    """skan ile dal tablosu: her dalın uçları, uzunluğu (mm) ve ortalama yarıçapı (mm).

    Yarıçap, dal boyunca iskelet vokselerindeki `radius` değerlerinin ortalamasıdır.
    """
    from skan import Skeleton, summarize

    skel = Skeleton(np.asarray(skeleton).astype(bool), spacing=tuple(float(s) for s in spacing))
    table = summarize(skel, separator="-")
    coords: dict[int, np.ndarray] = {}
    branches: list[Branch] = []
    for row in range(len(table)):
        src = int(table["node-id-src"].iloc[row])
        dst = int(table["node-id-dst"].iloc[row])
        length = float(table["branch-distance"].iloc[row])
        if src == dst or length <= 0:
            continue  # kendine dönen halka veya sıfır uzunluk: atılır
        path = np.rint(skel.path_coordinates(row)).astype(int)
        values = radius[path[:, 0], path[:, 1], path[:, 2]]
        branches.append(
            Branch(
                src=src,
                dst=dst,
                length_mm=length,
                radius_mm=float(np.mean(values)),
                path=path,
            )
        )
        coords[src] = path[0].astype(float)
        coords[dst] = path[-1].astype(float)
    if not branches:
        raise ValueError("Dal tablosu boş: iskelette kullanılabilir dal yok")
    return SkeletonGraph(
        coords=coords,
        branches=branches,
        notes={"skan_branches": int(len(table)), "used_branches": len(branches)},
    )


def keep_largest_subgraph(graph: SkeletonGraph) -> SkeletonGraph:
    """Çizgenin en büyük bağlı bileşenini tutar; atılan dal sayısını not eder."""
    neighbours = graph.neighbours()
    seen: set[int] = set()
    components: list[set[int]] = []
    for start in graph.coords:
        if start in seen:
            continue
        group: set[int] = set()
        queue = deque([start])
        seen.add(start)
        while queue:
            cur = queue.popleft()
            group.add(cur)
            for nxt, _ in neighbours[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        components.append(group)
    if len(components) <= 1:
        graph.notes["graph_components"] = len(components)
        return graph
    keep = max(components, key=len)
    branches = [b for b in graph.branches if b.src in keep and b.dst in keep]
    notes = dict(graph.notes)
    notes["graph_components"] = len(components)
    notes["dropped_branches_components"] = len(graph.branches) - len(branches)
    return SkeletonGraph(
        coords={k: v for k, v in graph.coords.items() if k in keep},
        branches=branches,
        notes=notes,
    )


# --------------------------------------------------------------------- 6. kök seçimi


def choose_root(
    graph: SkeletonGraph,
    affine: np.ndarray,
    *,
    liver: np.ndarray | None = None,
    ts_portal: np.ndarray | None = None,
) -> tuple[int, str]:
    """Kök düğümü seçer. (düğüm id, gerekçe) döner.

    Öncelik (plan madde 5.6):
    1. `ts_portal` (TotalSegmentator portal + dalak veni) varsa: o maskeye en yakın uç düğüm.
    2. Yoksa: en büyük yarıçaplı uç düğüm (yarıçap = düğüme bağlı dalların en büyüğü).

    `liver` verilirse karaciğer dışında kalan uçlar 1. ölçütte öncelik kazanır.
    """
    neighbours = graph.neighbours()
    ends = [n for n, links in neighbours.items() if len(links) == 1]
    if not ends:
        ends = list(graph.coords)  # halka: tüm düğümler aday

    def tip_radius(node: int) -> float:
        return max(graph.branches[i].radius_mm for _, i in neighbours[node])

    if ts_portal is not None:
        from scipy import ndimage

        outside = ~np.asarray(ts_portal).astype(bool)
        distance = ndimage.distance_transform_edt(outside)
        scored = []
        for node in ends:
            raw = np.rint(graph.coords[node]).astype(int)
            idx = tuple(int(np.clip(v, 0, s - 1)) for v, s in zip(raw, distance.shape, strict=True))
            # Karaciğer içindeki uçlar eşitlikte geri plana atılır (kök hilusa en uzak uçtur).
            in_liver = bool(liver[idx]) if liver is not None else False
            scored.append((float(distance[idx]), in_liver, -tip_radius(node), node))
        scored.sort()
        return int(scored[0][3]), "ts_portal_splenic maskesine en yakın uç"
    best = max(ends, key=lambda n: (tip_radius(n), -n))
    return int(best), "en büyük yarıçaplı uç"


# --------------------------------------------------------------------- 7. yönlendirme


def orient_from_root(graph: SkeletonGraph, root: int) -> tuple[dict[int, int], dict[int, int], int]:
    """Kökten en kısa yol ağacı (Dijkstra, ağırlık = uzunluk).

    (ebeveyn sözlüğü, düğüm -> dal indeksi, atılan kenar sayısı) döner.
    Döngü varsa ağaçta olmayan kenarlar atılır ve sayısı raporlanır; sonuç her zaman ağaçtır.
    """
    neighbours = graph.neighbours()
    dist = {root: 0.0}
    parent: dict[int, int] = {}
    via: dict[int, int] = {}
    heap: list[tuple[float, int]] = [(0.0, root)]
    done: set[int] = set()
    while heap:
        d, node = heapq.heappop(heap)
        if node in done:
            continue
        done.add(node)
        for nxt, bi in neighbours[node]:
            nd = d + graph.branches[bi].length_mm
            if nxt not in dist or nd < dist[nxt] - 1e-12:
                dist[nxt] = nd
                parent[nxt] = node
                via[nxt] = bi
                heapq.heappush(heap, (nd, nxt))
    dropped = len(graph.branches) - len(via)
    return parent, via, dropped


# --------------------------------------------------------------------- 5. budama


def prune_short_leaves(
    parent: dict[int, int],
    edges: dict[int, int],
    graph: SkeletonGraph,
    prune_mm: float = PRUNE_MM,
    passes: int = 1,
) -> tuple[dict[int, int], dict[int, int], int]:
    """Ucu açık (yaprak) ve `prune_mm`'den kısa dalları siler.

    `passes = 1` Weli'nin simülasyon v0 budamasıyla aynı davranıştır (tek geçiş).
    (ebeveyn, dal indeksi, silinen yaprak sayısı) döner.
    """
    parent = dict(parent)
    edges = dict(edges)
    removed = 0
    for _ in range(max(0, passes)):
        children: dict[int, int] = defaultdict(int)
        for par in parent.values():
            children[par] += 1
        drop = [
            node
            for node in parent
            if children[node] == 0 and graph.branches[edges[node]].length_mm < prune_mm
        ]
        if not drop:
            break
        for node in drop:
            parent.pop(node, None)
            edges.pop(node, None)
        removed += len(drop)
    return parent, edges, removed


def collapse_chains(
    parent: dict[int, int],
    edges: dict[int, int],
    graph: SkeletonGraph,
    root: int,
) -> tuple[dict[int, int], dict[int, tuple[float, float]]]:
    """Tek çocuklu ara düğümleri birleştirir (iskeletleştirme artığı).

    Uzunluklar toplanır, yarıçap uzunlukla ağırlıklandırılmış ortalama olur.
    (ebeveyn, düğüm -> (uzunluk_mm, yarıçap_mm)) döner.
    """
    metrics = {
        node: (graph.branches[bi].length_mm, graph.branches[bi].radius_mm)
        for node, bi in edges.items()
    }
    children: dict[int, list[int]] = defaultdict(list)
    for node, par in parent.items():
        children[par].append(node)
    parent = dict(parent)
    for node in sorted(set(parent) | {root}):
        if node == root or node not in parent:
            continue
        kids = [c for c in children[node] if parent.get(c) == node]
        if len(kids) != 1:
            continue
        kid = kids[0]
        up_len, up_rad = metrics[node]
        dn_len, dn_rad = metrics[kid]
        total = up_len + dn_len
        metrics[kid] = (total, (up_len * up_rad + dn_len * dn_rad) / total if total else dn_rad)
        parent[kid] = parent[node]
        children[parent[node]].append(kid)
        parent.pop(node)
        metrics.pop(node)
    return parent, metrics


# --------------------------------------------------------------------- 8–9. çıktı


def node_types(parent: dict[int, int], root: int) -> dict[int, str]:
    """root / branch / leaf."""
    has_child = set(parent.values())
    types = {root: "root"}
    for node in parent:
        types[node] = "branch" if node in has_child else "leaf"
    return types


def to_graph_json(
    parent: dict[int, int],
    metrics: dict[int, tuple[float, float]],
    graph: SkeletonGraph,
    root: int,
    *,
    case_id: str,
    dataset: str,
    mask_version: str,
    spacing: tuple[float, float, float],
    affine: np.ndarray,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Şemaya uygun graph.json sözlüğü üretir (düğüm id'leri 0'dan yeniden numaralanır)."""
    from nibabel.affines import apply_affine

    order = [root] + sorted(n for n in parent if n != root)
    remap = {old: new for new, old in enumerate(order)}
    types = node_types(parent, root)
    nodes = []
    for old in order:
        world = apply_affine(np.asarray(affine, dtype=float), graph.coords[old].astype(float))
        nodes.append(
            {
                "id": remap[old],
                "x": round(float(world[0]), 4),
                "y": round(float(world[1]), 4),
                "z": round(float(world[2]), 4),
                "type": types[old],
                "segment_id": None,  # segment atama Sprint 3
            }
        )
    edges = []
    for old, par in sorted(parent.items(), key=lambda kv: remap[kv[0]]):
        length, radius = metrics[old]
        edges.append(
            {
                "from": remap[par],
                "to": remap[old],
                "length_mm": round(float(length), 4),
                "radius_mm": round(float(radius), 4),
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "created_at": created_at or datetime.now(UTC).isoformat(timespec="seconds"),
        "case_id": case_id,
        "source": {"dataset": dataset, "mask_version": mask_version},
        "voxel_spacing_mm": [float(s) for s in spacing],
        "root_id": remap[root],
        "nodes": nodes,
        "edges": edges,
    }


# --------------------------------------------------------------------- tüm hat


def extract_graph(
    mask: np.ndarray,
    spacing: tuple[float, float, float],
    affine: np.ndarray,
    *,
    case_id: str,
    dataset: str,
    mask_version: str = "gt",
    liver: np.ndarray | None = None,
    ts_portal: np.ndarray | None = None,
    prune_mm: float = PRUNE_MM,
    prune_passes: int = 1,
    close_radius_vox: int = CLOSE_RADIUS_VOX,
    collapse: bool = True,
    iso_mm: float | None = ISO_MM,
    margin_vox: int = 4,
    created_at: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Maskeden graph.json'a tüm hat. (graph, notlar) döner.

    Notlar şemaya girmez (graph.schema.json `additionalProperties: false`); ayrı dosyaya yazılır.
    """
    cleaned, notes = clean_mask(mask, close_radius_vox)
    cropped, work_affine, offset = crop_to_mask(cleaned, affine, margin_vox)
    helpers = {
        name: _follow(extra, offset, cropped.shape)
        for name, extra in (("liver", liver), ("ts_portal", ts_portal))
        if extra is not None
    }
    work_spacing = tuple(float(s) for s in spacing)
    # Yarıçap, özgün (anizotropik) ızgarada ölçülür: uzaklık dönüşümü orada geometrik olarak
    # doğrudur. Yalnızca topoloji (iskelet) izotropik ızgara ister.
    radius = radius_field(cropped, work_spacing)
    if iso_mm:
        from scipy import ndimage

        source_affine = work_affine
        factors = tuple(float(s) / float(iso_mm) for s in spacing)
        cropped, work_spacing, work_affine = to_isotropic(cropped, spacing, source_affine, iso_mm)
        radius = _fit_values(ndimage.zoom(radius, factors, order=1), cropped.shape)
        helpers = {
            name: _fit(to_isotropic(extra, spacing, source_affine, iso_mm)[0], cropped.shape)
            for name, extra in helpers.items()
        }
    notes.update(
        {
            "crop_offset": list(offset),
            "work_spacing_mm": list(work_spacing),
            "iso_mm": float(iso_mm) if iso_mm else None,
        }
    )
    skeleton = skeletonize_mask(cropped)
    skeleton_graph = keep_largest_subgraph(branch_table(skeleton, work_spacing, radius))
    notes.update(skeleton_graph.notes)
    root, reason = choose_root(
        skeleton_graph,
        work_affine,
        liver=helpers.get("liver"),
        ts_portal=helpers.get("ts_portal"),
    )
    parent, edge_index, dropped = orient_from_root(skeleton_graph, root)
    parent, edge_index, pruned = prune_short_leaves(
        parent, edge_index, skeleton_graph, prune_mm, prune_passes
    )
    if collapse:
        parent, metrics = collapse_chains(parent, edge_index, skeleton_graph, root)
    else:
        metrics = {
            node: (skeleton_graph.branches[bi].length_mm, skeleton_graph.branches[bi].radius_mm)
            for node, bi in edge_index.items()
        }
    graph = to_graph_json(
        parent,
        metrics,
        skeleton_graph,
        root,
        case_id=case_id,
        dataset=dataset,
        mask_version=mask_version,
        spacing=spacing,  # şemadaki alan kaynak görüntünün aralığıdır
        affine=work_affine,
        created_at=created_at,
    )
    notes.update(
        {
            "case_id": case_id,
            "root_choice": reason,
            "dropped_edges_cycles": int(dropped),
            "pruned_leaves": int(pruned),
            "prune_mm": float(prune_mm),
            "prune_passes": int(prune_passes),
            "collapsed_chains": bool(collapse),
            "n_nodes": len(graph["nodes"]),
            "n_edges": len(graph["edges"]),
        }
    )
    return graph, notes

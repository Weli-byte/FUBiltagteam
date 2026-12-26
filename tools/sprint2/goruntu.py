"""Yerel CRLM/IRCAD dönüşümü ve QC. Proje kökünden çalıştırılır."""

import argparse
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import nibabel as nib
import numpy as np
import pydicom
from pydicom.pixels import iter_pixels
from scipy.ndimage import label

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "results"
NAMES = ("liver", "tumor", "portal_vein", "hepatic_vein")
ROI = [
    "liver",
    "spleen",
    "pancreas",
    "kidney_left",
    "kidney_right",
    "portal_vein_and_splenic_vein",
    "aorta",
    "inferior_vena_cava",
]
FLIP = np.diag([-1, -1, 1, 1])


def write_csv(name, rows, fields):
    p = OUT / name
    tmp = p.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(fields + [k for r in rows for k in r])))
        w.writeheader()
        w.writerows(rows)
    tmp.replace(p)


def read(p):
    return pydicom.dcmread(p, stop_before_pixels=True)


def name_for(s):
    k = re.sub("[^a-z0-9]", "", s.lower())
    if re.fullmatch(r"(?:liver)?tumou?r\d*", k):
        return "tumor"
    return {
        "liver": "liver",
        "portal": "portal_vein",
        "portalvein": "portal_vein",
        "hepatic": "hepatic_vein",
        "hepaticvein": "hepatic_vein",
    }.get(k)


def discover():
    cases = {}
    for f in (DATA / "raw/crlm").rglob("*"):
        if not f.is_file() or f.suffix.lower() not in {".dcm", ".dicom", ""}:
            continue
        try:
            d = read(f)
        except pydicom.errors.InvalidDicomError:
            if f.suffix:
                raise
            continue
        if d.get("Modality") not in {"CT", "SEG"}:
            continue
        m = re.fullmatch(r"CRLM-CT-1(\d{3})", str(d.PatientID))
        if not m:
            raise ValueError("Tanınmayan TCIA kimliği")
        series, segs = cases.setdefault("CRLM-" + m[1], (defaultdict(list), []))
        if d.Modality == "CT":
            series[str(d.SeriesInstanceUID)].append(f)
        else:
            segs.append(f)
    for f in (DATA / "raw/ircad").rglob("PATIENT_DICOM.zip"):
        m = re.fullmatch(r"3dircadb1[.-](\d+)", f.parent.name, re.I)
        if m:
            cases["IRCAD-" + m[1].zfill(2)] = (f, f.with_name("MASKS_DICOM.zip"))
    return cases


def same(a, b):
    return a.shape == b.shape and np.allclose(a.affine, b.affine, atol=0.08, rtol=0)


def rank_series(paths, segs):
    refs = {
        str(x.SeriesInstanceUID) for s in segs for x in read(s).get("ReferencedSeriesSequence", [])
    }
    ranked = []
    for uid, files in paths.items():
        d = read(files[0])
        desc = str(d.get("SeriesDescription", "")).lower()
        types = set(d.get("ImageType", []))
        orient = np.asarray(d.ImageOrientationPatient)
        if refs and uid not in refs:
            continue
        if "LOCALIZER" in types or re.search(
            r"scout|localizer|arterial|delayed|non.?contrast", desc
        ):
            continue
        score = (
            not bool(re.search(r"portal|venous|veineu", desc)),
            "ORIGINAL" not in types,
            abs(np.cross(orient[:3], orient[3:])[2]) < 0.90,
            float(d.get("SliceThickness") or np.inf),
            -len(files),
            uid,
        )
        ranked.append((score, files))
    if not ranked:
        raise ValueError("Uygun CT veya SEG referansı bulunamadı")
    return min(ranked)[1]


def convert(case, inputs, stage, clinical):
    src, seg = inputs
    is_cr = case.startswith("CRLM")
    dicoms = stage / "dicom"
    dicoms.mkdir()
    maskdir = stage / "mask"
    maskdir.mkdir()
    if is_cr:
        if not seg:
            raise ValueError("SEG eksik")
        files = rank_series(src, seg)
        for i, f in enumerate(files):
            target = dicoms / f"{i:05}.dcm"
            try:
                os.link(f, target)
            except OSError:
                shutil.copyfile(f, target)
    else:
        with zipfile.ZipFile(src) as z:
            for i, n in enumerate(v for v in z.namelist() if not v.endswith("/")):
                (dicoms / f"{i:05}.dcm").write_bytes(z.read(n))
    hs = [read(f) for f in dicoms.iterdir()]
    first = hs[0]
    if len(hs) < 2 or len({str(h.SeriesInstanceUID) for h in hs}) != 1:
        raise ValueError("Eksik veya karışık seri")
    ori = np.asarray(first.ImageOrientationPatient, dtype=float)
    pix = np.asarray(first.PixelSpacing, dtype=float)
    normal = np.cross(ori[:3], ori[3:])
    hs.sort(key=lambda h: np.dot(h.ImagePositionPatient, normal))
    pos = np.array([h.ImagePositionPatient for h in hs], dtype=float)
    step = (pos[-1] - pos[0]) / (len(hs) - 1)
    if np.dot(step, normal) <= 0 or not np.allclose(
        pos, pos[0] + np.outer(np.arange(len(hs)), step), rtol=0, atol=0.08
    ):
        raise ValueError("Düzensiz/eksik dilimler")

    def check_plane(d):
        return (
            (int(d.Columns), int(d.Rows)) == (int(first.Columns), int(first.Rows))
            and np.allclose(d.PixelSpacing, pix, atol=0.0001)
            and np.allclose(d.ImageOrientationPatient, ori, atol=0.0001)
        )

    if not all(check_plane(h) for h in hs):
        raise ValueError("Değişken DICOM düzlemi")
    aff = np.eye(4)
    aff[:3, :3] = np.column_stack((ori[:3] * pix[1], ori[3:] * pix[0], step))
    aff[:3, 3] = pos[0]
    aff = FLIP @ aff
    shape = (int(first.Columns), int(first.Rows), len(hs))
    subprocess.run(
        ["dcm2niix", "-b", "n", "-m", "y", "-z", "n", "-f", "ct", "-o", str(stage), str(dicoms)],
        check=True,
        capture_output=True,
    )
    volumes = list(stage.glob("*.nii"))
    if len(volumes) != 1:
        raise ValueError("Tek CT hacmi elde edilemedi")
    orig = nib.load(volumes[0])
    ct = nib.as_closest_canonical(orig)
    ref = nib.as_closest_canonical(nib.Nifti1Image(np.broadcast_to(np.uint8(0), shape), aff))
    if not same(ct, ref) or nib.aff2axcodes(ct.affine) != ("R", "A", "S"):
        raise ValueError("CT geometrisi uyuşmuyor")
    nib.save(ct, stage / "ct.nii.gz")
    arrays = {}

    def slice_at(v):
        hits = np.flatnonzero(np.max(abs(pos - np.asarray(v, dtype=float)), axis=1) <= 0.08)
        if len(hits) != 1:
            raise ValueError("Maske karesi CT ile eşleşmedi")
        return int(hits[0])

    def save_mask(k, a):
        im = nib.as_closest_canonical(nib.Nifti1Image(a, aff))
        im.header.set_xyzt_units("mm")
        if not same(im, ct):
            raise ValueError("Maske ve CT geometrisi farklı")
        nib.save(im, maskdir / (k + ".nii.gz"))

    if is_cr:
        uids = {str(h.SOPInstanceUID): i for i, h in enumerate(hs)}
        for f in seg:
            d = pydicom.dcmread(f)
            if (
                str(d.FrameOfReferenceUID) != str(first.FrameOfReferenceUID)
                or d.SegmentationType != "BINARY"
                or (d.Columns, d.Rows) != shape[:2]
            ):
                raise ValueError("SEG referansı veya tipi uyuşmuyor")
            names = {int(v.SegmentNumber): name_for(str(v.SegmentLabel)) for v in d.SegmentSequence}
            shared = d.SharedFunctionalGroupsSequence[0]
            for plane, g in zip(iter_pixels(d), d.PerFrameFunctionalGroupsSequence, strict=True):
                k = names[int(g.SegmentIdentificationSequence[0].ReferencedSegmentNumber)]
                if k is None:
                    continue
                orient = (g.get("PlaneOrientationSequence") or shared.PlaneOrientationSequence)[
                    0
                ].ImageOrientationPatient
                spacing = (g.get("PixelMeasuresSequence") or shared.PixelMeasuresSequence)[
                    0
                ].PixelSpacing
                if not np.allclose(orient, ori, atol=0.0001) or not np.allclose(
                    spacing, pix, atol=0.0001
                ):
                    raise ValueError("SEG düzlemi uyuşmuyor")
                iz = slice_at(g.PlanePositionSequence[0].ImagePositionPatient)
                for der in g.get("DerivationImageSequence", []):
                    if any(
                        uids.get(str(x.ReferencedSOPInstanceUID)) != iz
                        for x in der.get("SourceImageSequence", [])
                    ):
                        raise ValueError("SEG kaynak dilimi çelişkili")
                if k not in arrays:
                    arrays[k] = np.zeros(shape, dtype=np.uint8)
                arrays[k][:, :, iz] |= plane.T
        if not arrays:
            raise ValueError("Ortak SEG etiketi bulunamadı")
    else:
        with zipfile.ZipFile(seg) as z:
            groups = defaultdict(list)
            for n in z.namelist():
                if not n.endswith("/") and Path(n).parent.parent.name == "MASKS_DICOM":
                    groups[Path(n).parent.name].append(n)
            if not groups:
                raise ValueError("IRCAD maskeleri bulunamadı")
            for raw, files in sorted(groups.items()):
                a = np.zeros(shape, dtype=np.uint8)
                seen = set()
                for f in files:
                    d = pydicom.dcmread(io.BytesIO(z.read(f)))
                    iz = slice_at(d.ImagePositionPatient)
                    plane = d.pixel_array
                    if iz in seen or not check_plane(d) or not np.isin(plane, [0, 1, 255]).all():
                        raise ValueError("IRCAD maskesi uyumsuz: " + raw)
                    seen.add(iz)
                    a[:, :, iz] = plane.T != 0
                if len(seen) != shape[2]:
                    raise ValueError("Maske dilimi eksik")
                k = name_for(raw) or re.sub("[^a-z0-9]+", "_", raw.lower()).strip("_")
                if k == "tumor":
                    if k not in arrays:
                        arrays[k] = a.copy()
                    else:
                        arrays[k] |= a
                    if raw.lower() != k:
                        save_mask(raw.lower(), a)
                else:
                    save_mask(k, a)
    for k, a in arrays.items():
        save_mask(k, a)
    hu = np.asarray(ct.dataobj)
    p1, p99 = np.percentile(hu, [1, 99])
    sp = ct.header.get_zooms()
    th = float(first.SliceThickness)
    q = dict(
        case_id=case,
        orientation="RAS",
        shape="x".join(map(str, ct.shape)),
        spacing_x_mm=float(sp[0]),
        spacing_y_mm=float(sp[1]),
        spacing_z_mm=float(sp[2]),
        slice_thickness_mm=th,
        hu_min=float(hu.min()),
        hu_max=float(hu.max()),
        hu_p01=float(p1),
        hu_p99=float(p99),
        geometry_mismatch=0,
    )
    flags = []
    maskrows = []
    for f in sorted(maskdir.glob("*.nii.gz")):
        k = f.name[:-7]
        im = nib.load(f)
        a = np.asarray(im.dataobj)
        if not same(ct, im) or not np.isin(a, [0, 1]).all():
            raise ValueError("Maske QC: " + k)
        vox = int(np.count_nonzero(a))
        maskrows.append(
            dict(case_id=case, segment=k, voxel_count=vox, geometry_match=1, resampled=0)
        )
        if k in NAMES:
            comp, n = label(a)
            del comp
            q[k + "_components"] = n
            if k in ("portal_vein", "liver"):
                q[k + "_volume_ml"] = round(vox * abs(np.linalg.det(ct.affine[:3, :3])) / 1000, 4)
            if k == "portal_vein" and n > 1:
                flags.append("kopuk_maske")
    if th > 5:
        flags.append("kalin_dilim")
    if p99 < 100:
        flags.append("hu_suphe")
    q["missing_masks"] = "|".join(k for k in NAMES if not (maskdir / (k + ".nii.gz")).exists())
    q["flags"] = "|".join(flags)
    pid = "CRLM-CT-1" + case[-3:] if is_cr else src.parent.name
    return dict(
        qc=q,
        masks=maskrows,
        series=dict(
            case_id=case,
            source_case=pid,
            series_uid=str(first.SeriesInstanceUID),
            reason=(
                "SEG referansı, koleksiyon fazı, ORIGINAL/aksiyel, kalınlık, dilim sayısı"
                if is_cr
                else "PATIENT_DICOM tek BT"
            ),
            series_description=str(first.get("SeriesDescription", "")),
            clinical_match=pid in clinical if is_cr else "",
            orientation_before="".join(nib.aff2axcodes(orig.affine)),
            orientation_after="RAS",
            slices=len(hs),
        ),
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--full", action="store_true")
    args = p.parse_args()
    ledger = OUT / "sprint2_vaka"
    ledger.mkdir(parents=True, exist_ok=True)
    tmp = DATA / "sprint2_temp"
    tmp.mkdir(parents=True, exist_ok=True)
    cases = discover()
    chosen = []
    clinical = set()
    clinical_file = DATA / "raw/crlm/clinical/crlm_klinik.csv"
    if clinical_file.exists():
        with clinical_file.open(encoding="utf-8-sig") as f:
            clinical = {r["dicom_patient_id"] for r in csv.DictReader(f)}
    for source, expected in [("CRLM", 197), ("IRCAD", 20)]:
        group = sorted(k for k in cases if k.startswith(source))
        if len(group) < 5:
            raise SystemExit(source + " için beş pilot vaka bulunamadı")
        chosen.extend(group if args.full else group[:5])
        if args.full and len(group) != expected:
            print(f"Uyarı: {source} {len(group)}/{expected} vaka")
    failures = []
    for i, k in enumerate(chosen, 1):
        print(f"[{i}/{len(chosen)}] {k}", flush=True)
        d = k.split("-")[0].lower()
        ct = DATA / "nifti" / d / k / "ct.nii.gz"
        md = DATA / "masks" / d / k
        done = ledger / (k + ".json")
        inp = cases[k]
        files = (
            [p for fs in inp[0].values() for p in fs] + inp[1]
            if isinstance(inp[0], dict)
            else list(inp)
        )
        try:
            stamp = [[str(f), f.stat().st_size, f.stat().st_mtime_ns] for f in sorted(files)]
            if done.exists() and ct.exists():
                rec = json.loads(done.read_text(encoding="utf-8"))
                if rec.get("inputs") == stamp and all(
                    (md / (s["segment"] + ".nii.gz")).exists() for s in rec["masks"]
                ):
                    continue
            done.unlink(missing_ok=True)
            with tempfile.TemporaryDirectory(dir=tmp) as td:
                stage = Path(td)
                r = convert(k, inp, stage, clinical)
                r["inputs"] = stamp
                checkpoint = stage / "done.json"
                checkpoint.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
                ct.parent.mkdir(parents=True, exist_ok=True)
                md.parent.mkdir(parents=True, exist_ok=True)
                if md.exists():
                    md.replace(stage / "previous")
                (stage / "mask").replace(md)
                (stage / "ct.nii.gz").replace(ct)
                checkpoint.replace(done)
        except Exception as exc:
            failures.append(dict(case_id=k, error=str(exc)))
    rows = [
        json.loads((ledger / (k + ".json")).read_text(encoding="utf-8"))
        for k in chosen
        if (ledger / (k + ".json")).exists() and k not in {f["case_id"] for f in failures}
    ]
    write_csv(
        "qc_report.csv",
        [r["qc"] for r in rows],
        ["case_id", "liver_volume_ml", "portal_vein_volume_ml"],
    )
    write_csv("seri_secimi.csv", [r["series"] for r in rows], ["case_id", "series_uid"])
    write_csv(
        "seg_donusum_raporu.csv", [s for r in rows for s in r["masks"]], ["case_id", "segment"]
    )
    write_csv("donusum_hatalari.csv", failures, ["case_id", "error"])
    print(f"{len(rows)}/{len(chosen)} vaka doğrulandı.")
    if failures or (args.full and len(rows) != 217):
        sys.exit(1)


if __name__ == "__main__":
    main()

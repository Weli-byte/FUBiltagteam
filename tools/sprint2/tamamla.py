"""MSD isim eşleme ve gerçek TotalSegmentator koşuları."""

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import tarfile
import tempfile
import time
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from goruntu import DATA, OUT, ROI, same, write_csv


def msd():
    src = DATA / "raw/msd"
    a = src / "Task03_Liver"
    b = src / "Task08_HepaticVessel.tar"
    if not a.is_dir() or not b.exists():
        raise ValueError("Task03_Liver veya Task08_HepaticVessel.tar bulunamadı")
    with tarfile.open(b) as arc:
        names = [m.name for m in arc if m.isfile()]
    rows = []
    for task, container, members, prefix in [
        ("T03", a, [p.relative_to(a).as_posix() for p in a.rglob("*.nii.gz")], "liver"),
        ("T08", b, names, "hepaticvessel"),
    ]:
        cases = {}
        for m in members:
            path = Path(m)
            group = path.parent.name
            match = re.fullmatch(prefix + r"_(\d+)\.nii\.gz", path.name)
            if not match or group not in {"labelsTr", "imagesTr", "imagesTs"}:
                continue
            k = f"MSD-{task}-{int(match[1]):03}"
            split = "test" if group == "imagesTs" else "train"
            r = cases.setdefault(
                k,
                dict(
                    case_id=k,
                    task=task,
                    split=split,
                    image="",
                    label="",
                    source_container=str(container.relative_to(DATA)),
                ),
            )
            col = "label" if group == "labelsTr" else "image"
            if r[col] or r["split"] != split:
                raise ValueError(k + " yinelenen kaynak")
            r[col] = m
        if any(
            not x["image"] or (x["split"] == "train" and not x["label"]) for x in cases.values()
        ):
            raise ValueError("MSD eş eksik")
        rows.extend(cases.values())
    counts = [
        sum(r["task"] == t and r["split"] == s for r in rows)
        for t, s in [("T03", "train"), ("T08", "train"), ("T08", "test")]
    ]
    if counts != [131, 303, 140]:
        raise ValueError("MSD vaka sayıları uyuşmuyor: " + str(counts))
    write_csv("msd_isim_eslemesi.csv", sorted(rows, key=lambda x: x["case_id"]), ["case_id"])


def organs(device, one):
    import nibabel as nib
    import numpy as np
    from totalsegmentator.map_to_binary import class_map

    if set(ROI) - set(class_map["total"].values()):
        raise ValueError("TS sınıf listesi uyuşmuyor")
    out = DATA / "masks/ts"
    out.mkdir(parents=True, exist_ok=True)
    ledger = OUT / "sprint2_ts"
    ledger.mkdir(parents=True, exist_ok=True)
    ready = sorted((OUT / "sprint2_vaka").glob("*.json"))
    errors = []
    if one:
        ready = [f for f in ready if f.stem == one]
    if not ready:
        raise ValueError("Önce goruntu.py koşusunu tamamla")
    for f in ready:
        k = f.stem
        ct = DATA / "nifti" / k.split("-")[0].lower() / k / "ct.nii.gz"
        dest = out / k
        mark = ledger / (k + ".json")
        with ct.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        ver = version("TotalSegmentator")
        if mark.exists():
            prev = json.loads(mark.read_text(encoding="utf8"))
            if (
                prev["run"]["sha256"] == sha
                and prev["run"]["version"] == ver
                and all((dest / (r + ".nii.gz")).is_file() for r in ROI)
            ):
                continue
        mark.unlink(missing_ok=True)
        try:
            with tempfile.TemporaryDirectory(dir=out) as td:
                stage = Path(td)
                masks = stage / "masks"
                t = time.perf_counter()
                started = datetime.now(UTC).isoformat()
                subprocess.run(
                    [
                        "TotalSegmentator",
                        "-i",
                        str(ct),
                        "-o",
                        str(masks),
                        "--device",
                        device,
                        "--fast",
                        "--nr_thr_resamp",
                        "1",
                        "--nr_thr_saving",
                        "1",
                        "--roi_subset",
                        *ROI,
                    ],
                    check=True,
                )
                seconds = round(time.perf_counter() - t, 2)
                checked = []
                ref = nib.load(ct)
                for organ in ROI:
                    v = nib.load(masks / (organ + ".nii.gz"))
                    values = np.asanyarray(v.dataobj)
                    if not same(ref, v) or not np.isin(values, [0, 1]).all():
                        raise ValueError(f"{k} {organ} hatalı maske")
                    n = int(np.count_nonzero(values))
                    checked.append(dict(case_id=k, organ=organ, voxels=n, empty=int(n == 0)))
                run = dict(
                    case_id=k,
                    seconds=seconds,
                    device=device,
                    hardware=platform.processor() or platform.machine(),
                    version=ver,
                    sha256=sha,
                    started_utc=started,
                    mode="fast_3mm",
                )
                if dest.exists():
                    dest.replace(stage / "previous")
                masks.replace(dest)
                tmp = stage / "record"
                tmp.write_text(json.dumps(dict(run=run, masks=checked)), encoding="utf8")
                os.replace(tmp, mark)
        except Exception as e:
            errors.append(dict(case_id=k, error=str(e)))
        records = [json.loads(p.read_text(encoding="utf8")) for p in sorted(ledger.glob("*.json"))]
        write_csv("ts_sure.csv", [x["run"] for x in records], ["case_id", "seconds"])
        write_csv(
            "ts_bosluk.csv", [s for x in records for s in x["masks"]], ["case_id", "organ", "empty"]
        )
    write_csv("ts_hatalari.csv", errors, ["case_id", "error"])
    if errors:
        raise SystemExit("TS hata listesine bak: results/ts_hatalari.csv")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("islem", choices=["msd", "ts"])
    p.add_argument("--case")
    p.add_argument("--device", choices=["cpu", "gpu"], default="cpu")
    a = p.parse_args()
    if a.islem == "msd":
        msd()
    else:
        organs(a.device, a.case)
